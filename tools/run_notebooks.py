"""실습 노트북 검증: 해설은 오류 없이 끝까지, 문제지는 빈칸 상태에서 점검 셀이 실패하는지 본다.

    python -I -X utf8 tools/run_notebooks.py ch00
    python -I -X utf8 tools/run_notebooks.py "" --expect 24     # 전부, 문제·해설 합계가 24개가 아니면 실패
    python -I -X utf8 tools/run_notebooks.py ch00 --root <폴더>  # 기본: site/public/notebooks/<과목>
    python -I -X utf8 tools/run_notebooks.py ch12 --require-resources   # 자원이 없어 건너뛰면 실패(장 완료 판정)
    python -I -X utf8 tools/run_notebooks.py ch12 --resources <파일> --content <폴더>  # 기본: <content 폴더>/resources.yaml, content/<과목>
    EDU_SUBJECT=js python -I -X utf8 tools/run_notebooks.py ""   # 과목(기본 ai). --root·--content를 둘 다 주지 않으면
                                                                  # content/<과목>이 없을 때 멈춘다

- 해설: 모든 셀 실행, 오류 0이어야 통과. 걸린 시간을 출력한다(3-1 CPU 한도 확인용).
- 문제: 오류가 나도 계속 실행(allow_errors). "작성하세요" 셀마다 바로 다음 코드 셀(점검)이 실패하고,
  첫 빈칸 전 준비 셀은 오류가 없어야 정상(빈칸인데 통과하면 점검이 허술하다는 뜻).
- 자원: 노트북과 이름이 같은 장 원고의 프런트매터 resources: [id, …](content/<과목>/resources.yaml)가 하나라도
  없으면 그 장의 문제·해설을 실행 전에 건너뛴다. 건너뜀은 통과가 아니다(--require-resources·
  EDU_REQUIRE_RESOURCES=1이면 실패). --expect는 건너뛴 파일도 센다.
노트북 파일은 고치지 않는다(실행 결과를 저장하지 않음). 작업 폴더는 임시 폴더이고 끝나면 지운다.
커널은 EDU_DATA_DIR(없으면 ~/.cache/edu-app/data)로 데이터 위치를 안다. HF_HUB_CACHE·TORCH_HOME·EDU_DATA_DIR는
절대 경로로 확정해 넘긴다. 프런트매터·자원 선언이 잘못되면 선언 오류(건너뜀으로 세고 종료 1).
임시 폴더를 못 지우면 0.5초 간격으로 3회 다시 시도하고, 그래도 남으면 경고만 한다(종료 코드는 그대로).
"""
import os, re, shutil, sys, tempfile, time
from pathlib import Path

import nbformat as nbf
import yaml
from nbclient import NotebookClient

os.environ["HF_HUB_OFFLINE"] = "1"
sys.stdout.reconfigure(encoding="utf-8")
REPO = Path(__file__).resolve().parents[1]
ROOT = CONTENT = DECL = None                 # 기본값은 실행할 때 과목으로 정한다(site/public/notebooks/<과목>, content/<과목>,
                                             # content/<과목>/resources.yaml. --content를 주면 그 폴더의 resources.yaml)
LEFT = []                                    # 지우지 못한 임시 폴더


def subject():
    """과목(J1): 환경 변수 EDU_SUBJECT, 기본 ai. 이름이 이상하거나 content/<과목>이 없으면 멈춘다."""
    s = os.environ.get("EDU_SUBJECT") or "ai"
    if not re.fullmatch(r"[a-z][a-z0-9_-]*", s):
        sys.exit(f"[과목 오류] EDU_SUBJECT={s!r}: 과목 이름은 영문 소문자·숫자·-·_만 쓴다")
    if not (REPO / "content" / s).is_dir():
        sys.exit(f"[과목 없음] EDU_SUBJECT={s}: content/{s} 폴더가 없다")
    return s


# ── 자원 확인(check_snippets.py와 같은 규칙. torch·transformers는 import하지 않고 환경 변수만 본다) ──
KINDS = ("hf-model", "torch-weights", "dataset")


def hf_hub_cache():
    """huggingface_hub 0.36.2 constants.py 129~155행과 같은 규칙. 빈 문자열도 설정된 값이다."""
    home = os.path.join(os.path.expanduser("~"), ".cache")
    hf_home = os.path.expandvars(os.path.expanduser(
        os.environ.get("HF_HOME", os.path.join(os.environ.get("XDG_CACHE_HOME", home), "huggingface"))))
    legacy = os.environ.get("HUGGINGFACE_HUB_CACHE", os.path.join(hf_home, "hub"))
    return Path(os.path.abspath(os.path.expandvars(os.path.expanduser(os.environ.get("HF_HUB_CACHE", legacy)))))


def torch_home():
    """torch 2.11 hub.py _get_torch_home(184~191행)과 같은 규칙. expanduser만 하고 expandvars는 하지 않는다."""
    return Path(os.path.abspath(os.path.expanduser(
        os.environ.get("TORCH_HOME", os.path.join(os.environ.get("XDG_CACHE_HOME", "~/.cache"), "torch")))))


def data_dir():
    """EDU_DATA_DIR(이 저장소 규칙: 비어 있으면 기본값). 없으면 ~/.cache/edu-app/data."""
    v = os.environ.get("EDU_DATA_DIR")
    if not v:
        return Path.home() / ".cache" / "edu-app" / "data"
    return Path(os.path.abspath(os.path.expandvars(os.path.expanduser(v))))


def pin_env():
    """확정한 절대 경로를 실행 환경에 넘긴다(작업 폴더를 바꾸기 전에 부른다)."""
    os.environ["EDU_DATA_DIR"] = str(data_dir())
    os.environ["HF_HUB_CACHE"] = str(hf_hub_cache())
    os.environ["TORCH_HOME"] = str(torch_home())


def safe_rel(value):
    """상대 경로 조각만: 절대 경로·드라이브 문자·UNC·역슬래시·빈 조각·.. 를 거부한다."""
    return (isinstance(value, str) and value != "" and "\\" not in value and not value.startswith("/")
            and not re.match(r"[A-Za-z]:", value) and not os.path.isabs(value)
            and all(s not in ("", "..") for s in value.split("/")))


def decl_error(r):
    """자원 선언 항목 하나의 오류 설명. 없으면 None."""
    if not isinstance(r, dict):
        return f"항목이 키-값 묶음이 아니다: {r!r}"
    if not isinstance(r.get("id"), str) or not r["id"]:
        return f"id가 없다: {r!r}"
    if r.get("kind") not in KINDS:
        return f"{r['id']}: kind는 {', '.join(KINDS)} 중 하나: {r.get('kind')!r}"
    if not safe_rel(r.get("check")):
        return f"{r['id']}: check는 안전한 상대 경로여야 한다(절대 경로·드라이브·UNC·..·역슬래시 금지): {r.get('check')!r}"
    if r["kind"] == "hf-model":
        if len(r["check"].split("/")) != 2:
            return f"{r['id']}: hf-model의 check는 조직/이름 두 토막: {r['check']!r}"
        rev = r.get("revision")
        if rev is not None and (not safe_rel(str(rev)) or "/" in str(rev)):
            return f"{r['id']}: revision은 한 토막 상대 이름이어야 한다: {rev!r}"
    return None


def resource_path(r):
    """(허용 루트, 확인할 경로)."""
    if r["kind"] == "hf-model":
        root = hf_hub_cache()
        return root, root / ("models--" + r["check"].replace("/", "--"))
    if r["kind"] == "torch-weights":
        root = torch_home() / "hub" / "checkpoints"
        return root, root / r["check"]
    root = data_dir()                        # dataset
    return root, root / r["check"]


def inside(root, path):
    root, path = os.path.normcase(os.path.abspath(root)), os.path.normcase(os.path.abspath(path))
    try:
        return path != root and os.path.commonpath([root, path]) == root
    except ValueError:                       # 드라이브가 다르다
        return False


def resource_present(r):
    """hf-model은 snapshots 아래 항목이 있어야(revision이 있으면 snapshots/<revision>) 있음. 받다 끊긴 캐시를 거른다."""
    _, p = resource_path(r)
    if r["kind"] != "hf-model":
        return p.exists()
    snaps = p / "snapshots"
    if r.get("revision") is not None:
        return (snaps / str(r["revision"])).is_dir()
    return snaps.is_dir() and any(snaps.iterdir())


def chapter_resources(text):
    """원고 프런트매터의 resources 목록. 프런트매터나 resources 키가 없으면 [].
    ---로 시작하는데 닫는 ---가 없거나, YAML이 깨졌거나, resources 형식이 틀리면 ValueError(선언 오류)."""
    if not text.startswith("---"):
        return []
    lines = text.splitlines()
    if lines[0] != "---":
        raise ValueError(f"프런트매터 첫 줄은 ---만 있어야 한다: {lines[0]!r}")
    end = next((j for j in range(1, len(lines)) if lines[j] == "---"), None)
    if end is None:
        raise ValueError("프런트매터를 닫는 --- 줄이 없다")
    try:
        fm = yaml.safe_load("\n".join(lines[1:end]))
    except yaml.YAMLError as e:
        raise ValueError(f"프런트매터 YAML 해석 실패: {e}") from None
    if fm is None:
        # 본문이 완전히 비어 있을 때만 "선언 없음". null·~ 같은 값은 선언 오류다(조용히 실행되지 않게)
        if "\n".join(lines[1:end]).strip() == "":
            return []
        raise ValueError("프런트매터가 비어 있지 않은데 값이 null이다")
    if not isinstance(fm, dict):
        raise ValueError("프런트매터가 키-값 묶음이 아니다")
    if "resources" not in fm:
        return []
    ids = fm["resources"]
    if not isinstance(ids, list) or not all(isinstance(i, str) and i for i in ids):
        raise ValueError(f"resources는 비지 않은 문자열 목록이어야 한다: {ids!r}")
    return ids


def missing_resources(ids, decl_path):
    """(없는 자원 id 목록, 선언 오류 목록). ids가 비면 선언 파일을 읽지 않는다."""
    if not ids:
        return [], []
    if not Path(decl_path).is_file():
        return list(ids), [f"자원 선언 파일이 없다: {decl_path}"]
    try:
        items = yaml.safe_load(Path(decl_path).read_text(encoding="utf-8")) or []
    except yaml.YAMLError as e:
        return list(ids), [f"자원 선언 파일 YAML 해석 실패: {e}"]
    if not isinstance(items, list):
        return list(ids), ["자원 선언 파일은 항목 목록이어야 한다"]
    decl, errors = {}, []
    for r in items:
        err = decl_error(r) or (f"id 중복: {r['id']}" if r["id"] in decl else None)
        if err:
            errors.append(f"잘못된 자원 선언: {err}")
        else:
            decl[r["id"]] = r
    missing = []
    for i in ids:
        if i not in decl:
            errors.append(f"선언되지 않은 자원 id: {i}")
            missing.append(i)
            continue
        root, p = resource_path(decl[i])
        if not inside(root, p):
            errors.append(f"{i}: 확인 경로가 허용 루트 밖이다: {p} (루트 {root})")
            missing.append(i)
        elif not resource_present(decl[i]):
            missing.append(i)
    return missing, errors


def remove_tree(path, tries=3, wait=0.5):
    """임시 폴더 삭제. 실패하면 wait초 간격으로 최대 tries회 다시 시도. 끝내 못 지우면 False."""
    for i in range(tries + 1):
        shutil.rmtree(path, ignore_errors=True)
        if not os.path.exists(path):
            return True
        if i < tries:
            time.sleep(wait)
    return False


def report(found, ran, skipped, passed, failed, require, note="자원 없음"):
    """요약 한 줄과 종료 코드. 발견 = 실행 + 건너뜀, 실행 = 통과 + 실패."""
    assert found == ran + skipped and ran == passed + failed, (found, ran, skipped, passed, failed)
    print(f"발견 {found} · 실행 {ran} · 건너뜀 {skipped} · 통과 {passed} · 실패 {failed}")
    if skipped:
        print(f"!!! 건너뜀 {skipped}개는 통과가 아니다({note})" + (" — --require-resources라 실패로 본다" if require else ""))
    return 1 if failed or (skipped and require) else 0


def chapter_missing(stem):
    """노트북 이름(stem)과 같은 장 원고의 자원 확인. 원고가 없으면 자원 선언도 없는 것으로 본다."""
    md = CONTENT / f"{stem}.md"
    if not md.is_file():
        same = list(CONTENT.glob(f"{stem[:4]}_*.md"))
        md = same[0] if len(same) == 1 else None
    if md is None:
        return [], []
    try:
        return missing_resources(chapter_resources(md.read_text(encoding="utf-8")), DECL)
    except Exception as e:                   # 프런트매터 형식 오류 등
        return [], [f"{md.name}: {e}"]


def run(path, allow_errors):
    nb = nbf.read(path, as_version=4)
    t0 = time.perf_counter()
    work = tempfile.mkdtemp(prefix="nb_")
    try:
        NotebookClient(nb, timeout=600, kernel_name="python3", allow_errors=allow_errors,
                       resources={"metadata": {"path": work}}).execute()
    finally:                                 # execute()가 커널을 끈 뒤 지운다(실패해도 검사 결과는 그대로)
        if not remove_tree(work):
            LEFT.append(work)
    errors = [i for i, c in enumerate(nb.cells) if c.cell_type == "code"
              and any(o.get("output_type") == "error" for o in c.get("outputs", []))]
    return time.perf_counter() - t0, errors, nb


def main(prefix, expect=None, require=False):
    bad = 0
    sols = sorted((ROOT / "해설").glob(f"{prefix}*.ipynb"))
    probs = sorted((ROOT / "문제").glob(f"{prefix}*.ipynb"))
    found = len(sols) + len(probs)
    if found == 0 or (expect is not None and found != expect):
        print(f"[파일 수 이상] {ROOT}에서 {found}개 (기대 {expect if expect is not None else '1개 이상'})")
        report(found, 0, found, 0, 0, require, note="파일 수 이상으로 실행 안 함")
        sys.exit(1)

    # 실행 전에 장별 자원을 본다. 없는 장은 문제·해설을 함께 건너뛴다.
    status = {stem: chapter_missing(stem) for stem in sorted({p.stem for p in sols + probs})}
    res_errors = sorted({e for _, errs in status.values() for e in errs})
    for e in res_errors:
        print(f"[자원 선언 오류] {e}")
    skip = {stem for stem, (miss, errs) in status.items() if miss or errs}
    skipped = 0
    for kind, paths in (("해설", sols), ("문제", probs)):
        for path in paths:
            if path.stem in skip:
                skipped += 1
                miss = status[path.stem][0]
                print(f"[{kind} 건너뜀] {path.name}: " + (f"없는 자원 {', '.join(miss)}" if miss else "자원 선언 오류"))
    sols = [p for p in sols if p.stem not in skip]
    probs = [p for p in probs if p.stem not in skip]

    for path in sols:
        try:
            sec, errors, _ = run(path, allow_errors=False)
            print(f"[해설 통과] {path.name} {sec:.1f}s")
        except Exception as e:
            bad += 1
            print(f"[해설 실패] {path.name}\n{str(e)[-1500:]}")
    for path in probs:
        try:
            sec, errors, nb = run(path, allow_errors=True)
        except Exception as e:               # 커널 사망·시간 초과 등
            bad += 1
            print(f"[문제 실패] {path.name}\n{str(e)[-1500:]}")
            continue
        code = [i for i, c in enumerate(nb.cells) if c.cell_type == "code"]
        todo = [i for i in code if nb.cells[i].source.startswith("# 작성하세요")]
        checks = [next((j for j in code if j > i), None) for i in todo]   # 빈칸 바로 다음 코드 셀
        loose = [i for i, j in zip(todo, checks) if j not in errors]       # 빈칸인데 점검 통과
        setup = [i for i in errors if i < (todo[0] if todo else len(nb.cells))]  # 첫 빈칸 전 준비 셀 오류
        ok = not loose and not setup
        bad += not ok
        print(f"[문제 {'정상' if ok else '이상'}] {path.name} 빈칸 {len(todo)}개 중 점검 실패 "
              f"{len(todo) - len(loose)}개, 준비 셀 오류 {len(setup)}개, {sec:.1f}s")
        if loose:
            print("  빈칸인데 점검이 통과한 셀:", loose)

    for w in LEFT:
        print(f"[임시 폴더 남음] {w}")
    if LEFT:
        print("[경고] 임시 폴더를 지우지 못했다(파일을 쥔 프로세스가 있을 수 있다). 검사 결과에는 영향 없음")
    ran = len(sols) + len(probs)
    code = report(found, ran, skipped, ran - bad, bad, require,
                  note="자원 없음" if not res_errors else "자원 없음·선언 오류")
    sys.exit(1 if res_errors else code)


if __name__ == "__main__":
    pin_env()                                # 커널이 절대 경로로 데이터·캐시 위치를 알게(내려받기는 노트북이 download=False로 막는다)
    args = sys.argv[1:]
    expect = None
    require = os.environ.get("EDU_REQUIRE_RESOURCES") == "1"
    if "--root" in args:
        i = args.index("--root"); ROOT = Path(args[i + 1]).resolve(); del args[i:i + 2]
    if "--content" in args:
        i = args.index("--content"); CONTENT = Path(args[i + 1]).resolve(); del args[i:i + 2]
    if "--resources" in args:
        i = args.index("--resources"); DECL = Path(args[i + 1]).resolve(); del args[i:i + 2]
    if "--expect" in args:
        i = args.index("--expect"); expect = int(args[i + 1]); del args[i:i + 2]
    if "--require-resources" in args:
        args.remove("--require-resources"); require = True
    if ROOT is None or CONTENT is None:
        s = subject()
        ROOT = ROOT or REPO / "site" / "public" / "notebooks" / s
        CONTENT = CONTENT or REPO / "content" / s
    DECL = DECL or CONTENT / "resources.yaml"
    main(args[0] if args else "", expect, require)
