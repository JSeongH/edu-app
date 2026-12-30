"""원고의 코드 블록을 위에서부터 한 프로세스에서 차례로 실행하고, 바로 뒤 출력 블록과 대조한다.

    python -I -X utf8 tools/check_snippets.py content/<과목>/ch04_….md   # 예: content/ai/ch04_학습이란_선형_회귀를_직접.md
    python -I -X utf8 tools/check_snippets.py <원고> --require-resources   # 자원이 없어 건너뛰면 실패(장 완료 판정)
    python -I -X utf8 tools/check_snippets.py <원고> --resources <파일>    # 자원 선언 파일(기본: 원고 폴더의 resources.yaml, 곧 content/<과목>/resources.yaml)

작성 PC가 아닌 곳(CI 등)에서는 EDU_SKIP_PC=1 로 실행한다. 그러면 pc·text 블록은 대조하지 않고
앞 python 블록이 오류 없이 실행되어 출력이 비어 있지 않은지만 본다(docs/02_품질기준.md G2-1).

- ```python      실행한다.
- ```python norun 실행하지 않는다(미실행 표시용). 앞 블록의 출력과 이어지지 않게 끊는다.
- ```output      바로 앞 python 블록의 출력과 정확히 같아야 한다(앞뒤 공백 무시).
- ```text        이 PC의 모델 출력(LLM처럼 모델·버전에 따라 달라질 수 있는 것). 이 PC에서는 정확히 같아야 한다.
- ```pc          이 PC 환경 값(버전·GPU 등). 이 PC에서는 정확히 같아야 한다.
- ```bash        터미널 명령. 실행하지 않고 보여 주기만 한다. 앞 블록의 출력과 이어지지 않게 끊는다.
- ```sample      시간처럼 실행마다 달라지는 출력. 대조하지 않고 실제 출력만 보여 준다.
                  bash 블록 뒤에도 쓸 수 있다(실행하지 않으므로 보여 주기만 한다).
- ```c           C17 프로그램 한 개. gcc -std=c17 -Wall -Wextra -pedantic -Werror로 빌드해 실행하고,
                  뒤 output·pc·sample 블록과 python 블록처럼 대조한다(netsec·cs). 블록끼리 상태를 나누지 않는다.
- ```c norun     실행하지 않는 C 코드(정의되지 않은 동작 예처럼).
- ```dockerfile·compose·nft·conf  파일 내용을 보여 주기만 한다(netsec·cs).
- ```lab         bash 블록 바로 뒤에만 온다. 실험실·작성 환경에서 실행한 결과로, 여기서는 대조하지 않는다.
                  tools/check_lab.py가 tools/lab/<과목>/chNN/run.sh를 다시 돌려 대조한다(작성 환경 전용).
그 밖의 태그, 짝 없는 출력 블록, 실행 블록 0개는 실패로 센다. 블록 안의 sys.exit()·KeyboardInterrupt도 그 블록의 실패다.
작업 폴더는 임시 폴더라서 A-3 cached 같은 파일이 원고 폴더에 남지 않는다. 끝나면 지운다.
노트북 커널처럼 작업 폴더를 import 경로에 넣는다(09장 car_features.py).

프런트매터 resources: [id, …]의 자원(content/<과목>/resources.yaml)이 하나라도 없으면 실행 전에 장 전체를 건너뛴다.
건너뜀은 통과가 아니다. 종료 코드는 0이지만(--require-resources·EDU_REQUIRE_RESOURCES=1이면 1) 요약에 표시한다.
프런트매터·자원 선언이 잘못되면 선언 오류(건너뜀으로 세고 종료 1).
실행 코드는 EDU_DATA_DIR(없으면 ~/.cache/edu-app/data)로 데이터 위치를 안다. HF_HUB_CACHE·TORCH_HOME·EDU_DATA_DIR는
작업 폴더를 바꾸기 전에 절대 경로로 확정해 넘긴다.
"""
import contextlib, io, os, re, shutil, sys, tempfile, time, traceback
from pathlib import Path

import yaml

os.environ["HF_HUB_OFFLINE"] = "1"          # 검증 중 내려받기 금지
sys.stdout.reconfigure(encoding="utf-8")
REPO = Path(__file__).resolve().parents[1]


# ── 자원 확인(run_notebooks.py와 같은 규칙. torch·transformers는 import하지 않고 환경 변수만 본다) ──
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


pin_env()                                    # 실행 코드가 데이터 위치를 알게(내려받기는 원고가 download=False로 막는다)

args = sys.argv[1:]
decl_path = None                             # 기본: 원고와 같은 과목 폴더의 resources.yaml(content/<과목>/resources.yaml)
if "--resources" in args:
    i = args.index("--resources"); decl_path = Path(args[i + 1]).resolve(); del args[i:i + 2]
require = os.environ.get("EDU_REQUIRE_RESOURCES") == "1"
if "--require-resources" in args:
    args.remove("--require-resources"); require = True

src = Path(args[0]).resolve()
decl_path = decl_path or src.parent / "resources.yaml"
text = src.read_text(encoding="utf-8")
try:
    missing, res_errors = missing_resources(chapter_resources(text), decl_path)
except Exception as e:                       # 프런트매터 형식 오류 등
    missing, res_errors = [], [f"{src.name}: {e}"]
if missing or res_errors:
    for e in res_errors:
        print(f"[자원 선언 오류] {e}")
    print(f"[건너뜀] {src.name}: " + (f"없는 자원 {', '.join(missing)}" if missing else "자원 선언 오류"))
    code = report(1, 0, 1, 0, 0, require, note="자원 없음" if not res_errors else "자원 선언 오류")
    sys.exit(1 if res_errors else code)

blocks = re.findall(r"^```([^\n]*)\n(.*?)^```\s*$", text, re.M | re.S)
ns, fails, n_run, last_out, after_bash = {"__name__": "__snippet__"}, 0, 0, None, False
SKIP_PC = os.environ.get("EDU_SKIP_PC") == "1"
count = {"output 대조": 0, "pc 대조": 0, "pc 생략": 0, "sample(대조 안 함)": 0, "미실행(bash·norun)": 0, "C 실행": 0, "lab(check_lab.py 대조)": 0}


def run_c(body, i):
    """C 블록 하나를 빌드·실행해 표준 출력을 돌려준다. 실패하면 None."""
    import subprocess
    d = tempfile.mkdtemp(prefix="csnip_", dir=work)
    src_c, exe = os.path.join(d, "main.c"), os.path.join(d, "main")
    with open(src_c, "w", encoding="utf-8") as f:
        f.write(body)
    b = subprocess.run(["gcc", "-std=c17", "-Wall", "-Wextra", "-pedantic", "-Werror", src_c, "-o", exe, "-lm"],
                       capture_output=True, text=True)
    if b.returncode != 0:
        fail(f"[C 빌드 실패] 블록 {i}\n{b.stderr[:2000]}")
        return None
    r = subprocess.run([exe], capture_output=True, text=True, timeout=30, cwd=d)
    if r.returncode != 0:
        fail(f"[C 실행 실패] 블록 {i}: 종료 코드 {r.returncode}\n{r.stderr[:1000]}")
        return None
    return r.stdout


def fail(msg):
    global fails
    fails += 1
    print(msg)


work = tempfile.mkdtemp(prefix="snip_")
try:
    os.chdir(work)
    sys.path.insert(0, work)                 # 노트북처럼 작업 폴더의 .py를 import할 수 있게(09장)
    for i, (info, body) in enumerate(blocks):
        info = info.strip()
        if info == "python":
            n_run += 1
            buf, t0 = io.StringIO(), time.perf_counter()
            try:
                with contextlib.redirect_stdout(buf):
                    exec(compile(body, f"<block {i}>", "exec"), ns)
            except BaseException:            # sys.exit()·KeyboardInterrupt도 그 블록의 실패로 세고 계속한다
                fail(f"[실패] 블록 {i}\n{body[:200]}\n{traceback.format_exc()}")
            last_out = buf.getvalue()
            after_bash = False
            print(f"[실행] 블록 {i} ({time.perf_counter() - t0:.1f}s)")
        elif info == "c":
            count["C 실행"] += 1
            last_out = run_c(body, i)
            after_bash = False
            print(f"[C 실행] 블록 {i}")
            continue
        elif info in ("python norun", "bash", "c norun", "dockerfile", "compose", "nft", "conf"):
            count["미실행(bash·norun)"] += 1
            last_out = None
            after_bash = info == "bash"
            continue
        elif info == "lab":
            if not after_bash:
                fail(f"[짝 없음] 블록 {i}: lab 블록은 bash 블록 바로 뒤에만 쓴다")
            count["lab(check_lab.py 대조)"] += 1
            after_bash = False
            continue
        elif info == "sample" and after_bash:
            count["sample(대조 안 함)"] += 1
            after_bash = False
            continue
        elif info in ("output", "text", "pc", "sample"):
            if last_out is None:
                fail(f"[짝 없음] 블록 {i}: 바로 앞에 실행한 python 블록이 없는 {info} 블록")
            elif info in ("text", "pc") and SKIP_PC:
                count["pc 생략"] += 1
                if not last_out.strip():
                    fail(f"[출력 없음] 블록 {i}: 작성 PC 밖에서 {info} 블록의 앞 실행 출력이 비어 있다")
            elif info in ("output", "text", "pc"):
                count["output 대조" if info == "output" else "pc 대조"] += 1
                if last_out.strip() != body.strip():
                    fail(f"[불일치] 블록 {i}\n--- 원고\n{body.rstrip()}\n--- 실제\n{last_out.rstrip()}")
            elif info == "sample":
                count["sample(대조 안 함)"] += 1
                print(f"[시간] 블록 {i}\n--- 원고\n{body.rstrip()}\n--- 실제\n{last_out.rstrip()}")
            last_out = None
            after_bash = False
        else:
            fail(f"[알 수 없는 태그] 블록 {i}: {info!r}")
    if n_run == 0:
        fail("[실패] 실행한 python 블록이 없음")
    print(f"\n실행 {n_run}개, " + ", ".join(f"{k} {v}개" for k, v in count.items()) + f", 실패·불일치 {fails}개")
finally:
    os.chdir(tempfile.gettempdir())          # 윈도는 현재 폴더를 지울 수 없다
    if not remove_tree(work):                # 정리 실패로 검사를 실패시키지 않는다
        print(f"[임시 폴더 남음] {work}")
        print("[경고] 임시 폴더를 지우지 못했다(파일을 쥔 프로세스가 있을 수 있다). 검사 결과에는 영향 없음")
sys.exit(report(1, 1, 0, 0 if fails else 1, 1 if fails else 0, require))
