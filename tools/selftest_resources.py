"""자원 계약 시험: check_snippets.py·run_notebooks.py가 자원이 없는 장을 실행 전에 건너뛰는지 본다.

    python -I -X utf8 tools/selftest_resources.py

임시 폴더에 가짜 장 원고·노트북(문제·해설)·자원 선언·캐시를 만들고 두 도구를 하위 프로세스로 돌린다.
저장소에는 아무것도 남기지 않는다(시험 폴더는 만든 직후부터 try/finally로 지운다).
노트북 커널을 여러 번 띄우므로 몇 분 걸린다.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

import nbformat as nbf

sys.stdout.reconfigure(encoding="utf-8")
TOOLS = Path(__file__).resolve().parent
SUMMARY = re.compile(r"발견 (\d+) · 실행 (\d+) · 건너뜀 (\d+) · 통과 (\d+) · 실패 (\d+)")
SNIP, NBT = "check_snippets.py", "run_notebooks.py"
FENCE = "`" * 3
results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(f"{'통과' if ok else '실패'}  {name}" + ("" if ok else f"\n{detail}"))


BASE = Path(tempfile.mkdtemp(prefix="selftest_res_"))
try:
    TMP, DATA, HF, TORCH, MARK = (BASE / n for n in ("tmp", "data", "hf", "torch", "mark"))
    CONTENT, NB, DECL = BASE / "content" / "ai", BASE / "nb", BASE / "resources.yaml"

    # ── 가짜 자원 선언과 캐시 ──
    def write_decl(revision=None, data_check="FAKE/raw", hf_check="org/model", torch_check="w.pth"):
        hf = {"id": "fake-hf", "kind": "hf-model", "source": "org/model", "size_mb": 1, "check": hf_check, "used_by": ["ch90"]}
        if revision is not None:
            hf["revision"] = revision
        DECL.write_text(json.dumps([                 # JSON은 YAML이기도 하다
            {"id": "fake-data", "kind": "dataset", "source": "x", "size_mb": 1, "check": data_check, "used_by": ["ch90"]},
            hf,
            {"id": "fake-torch", "kind": "torch-weights", "source": "x", "size_mb": 1, "check": torch_check, "used_by": ["ch90"]},
        ]), encoding="utf-8")

    def make_resources(data=True, hf=True, torch=True, hf_root=None, torch_root=None, snapshot="abc123"):
        """hf: snapshots/<snapshot>까지 만든다. snapshot=None이면 빈 snapshots(받다 끊긴 캐시)."""
        hf_root, torch_root = hf_root or HF, torch_root or TORCH
        for p in (DATA / "FAKE", HF, TORCH, BASE / "hub", BASE / "xdg", BASE / "old_hf", BASE / "hfu",
                  BASE / "models--org--model"):
            shutil.rmtree(p, ignore_errors=True)
        if data:
            (DATA / "FAKE" / "raw").mkdir(parents=True)
        if hf:
            snaps = hf_root / "models--org--model" / "snapshots"
            (snaps / snapshot if snapshot else snaps).mkdir(parents=True)
        if torch:
            (torch_root / "hub" / "checkpoints").mkdir(parents=True)
            (torch_root / "hub" / "checkpoints" / "w.pth").write_bytes(b"0")

    # ── 가짜 장 원고 ──
    def raw_chapter(stem, text):
        (CONTENT / f"{stem}.md").write_text(text, encoding="utf-8")

    def chapter(stem, resources, body, out):
        front = "---\ntitle: 가짜\n" + (f"resources: [{', '.join(resources)}]\n" if resources is not None else "") + "---\n\n"
        raw_chapter(stem, f"{front}# 가짜\n\n{FENCE}python\n{body}\n{FENCE}\n\n{FENCE}output\n{out}\n{FENCE}\n")

    write_decl()
    CONTENT.mkdir(parents=True)
    for d in (TMP, MARK, DATA):
        d.mkdir(parents=True, exist_ok=True)
    mark_code = "import os, pathlib\npathlib.Path({!r}, {!r}).write_text('x')"
    abs_env = "os.path.isabs(os.environ['HF_HUB_CACHE']) and os.path.isabs(os.environ['TORCH_HOME'])"
    env_code = f"print(os.environ['EDU_DATA_DIR'] == {str(DATA)!r}, os.environ['HF_HUB_OFFLINE'], {abs_env})"
    chapter("ch90_자원있음", ["fake-data", "fake-hf", "fake-torch"],
            mark_code.format(str(MARK), "snip_ch90") + "\n" + env_code, "True 1 True")
    chapter("ch91_자원선언없음", None,
            "import os\nfrom pathlib import Path\n"
            "print(os.environ['EDU_DATA_DIR'] == str(Path.home() / '.cache' / 'edu-app' / 'data'))", "True")
    chapter("ch92_선언안된자원", ["no-such-id"], "print(1)", "1")
    chapter("ch93_불일치", None, "print(1)", "2")
    chapter("ch94_해설오류", None, "print(1)", "1")
    # 프런트매터 형식(TOOL-01)
    body = f"# 가짜\n\n{FENCE}python\nprint(1)\n{FENCE}\n\n{FENCE}output\n1\n{FENCE}\n"
    raw_chapter("ch80_닫힘없음", "---\ntitle: 가짜\nresources: [fake-data]\n\n" + body)
    raw_chapter("ch81_YAML오류", "---\ntitle: [가짜\n---\n\n" + body)
    raw_chapter("ch82_null", "---\ntitle: 가짜\nresources:\n---\n\n" + body)
    raw_chapter("ch83_숫자항목", "---\ntitle: 가짜\nresources: [fake-data, 3]\n---\n\n" + body)
    raw_chapter("ch84_문자열", "---\ntitle: 가짜\nresources: fake-data\n---\n\n" + body)
    raw_chapter("ch85_프런트매터없음", body)
    raw_chapter("ch88_본문null", "---\nnull\n---\n\n" + body)  # TOOL-R01: 본문 전체가 null이면 선언 오류
    raw_chapter("ch89_본문물결", "---\n~\n---\n\n" + body)
    raw_chapter("ch79_빈본문", "---\n---\n\n" + body)  # 본문이 완전히 비어 있으면 선언 없음
    # 블록 안 SystemExit·KeyboardInterrupt(TOOL-05)
    raw_chapter("ch86_종료블록", f"# 가짜\n\n{FENCE}python\nimport sys\nsys.exit(3)\n{FENCE}\n\n"
                                 f"{FENCE}python\nraise KeyboardInterrupt\n{FENCE}\n\n"
                                 f"{FENCE}python\nprint('뒤 블록')\n{FENCE}\n\n{FENCE}output\n뒤 블록\n{FENCE}\n")
    # 작업 폴더 안 파일을 연 채로 둔다(TOOL-06, 윈도에서는 지울 수 없다)
    raw_chapter("ch87_잠금", f"# 가짜\n\n{FENCE}python\nheld = open('lock.txt', 'w')\nprint('잠금')\n{FENCE}\n\n"
                             f"{FENCE}output\n잠금\n{FENCE}\n")

    # ── 가짜 노트북(문제·해설) ──
    def notebook(kind, stem, cells):
        nb = nbf.v4.new_notebook()
        nb.cells = [nbf.v4.new_code_cell(c) for c in cells]
        (NB / kind).mkdir(parents=True, exist_ok=True)
        nbf.write(nb, NB / kind / f"{stem}.ipynb")

    nb_env = (f"assert os.environ['EDU_DATA_DIR'] == {str(DATA)!r}, os.environ['EDU_DATA_DIR']\n"
              f"assert os.environ['HF_HUB_OFFLINE'] == '1'\nassert {abs_env}")
    for stem in ("ch90_자원있음", "ch91_자원선언없음", "ch92_선언안된자원",
                 "ch80_닫힘없음", "ch81_YAML오류", "ch82_null", "ch83_숫자항목", "ch84_문자열", "ch85_프런트매터없음",
                 "ch88_본문null", "ch89_본문물결", "ch79_빈본문"):
        tag = stem[:4]
        notebook("해설", stem, [mark_code.format(str(MARK), f"sol_{tag}") + "\n" + nb_env, "answer = 3", "assert answer == 3"])
        notebook("문제", stem, [mark_code.format(str(MARK), f"prob_{tag}") + "\n" + nb_env,
                                "# 작성하세요\nanswer = None", "assert answer == 3"])
    notebook("해설", "ch94_해설오류", ["raise RuntimeError('일부러 낸 오류')"])

    # ── 실행 도우미 ──
    def env(**over):
        e = {k: v for k, v in os.environ.items()
             if not k.startswith(("EDU_", "HF_", "HUGGINGFACE_")) and k not in ("TORCH_HOME", "XDG_CACHE_HOME")}
        e.update(TEMP=str(TMP), TMP=str(TMP), TMPDIR=str(TMP), EDU_DATA_DIR=str(DATA),
                 HF_HUB_CACHE=str(HF), TORCH_HOME=str(TORCH), SELFTEST_BASE=str(BASE))
        for k, v in over.items():
            if v is None:
                e.pop(k, None)
            else:
                e[k] = v
        return e

    def run(tool, args, **over):
        for m in MARK.iterdir():
            m.unlink()
        t0 = time.perf_counter()
        p = subprocess.run([sys.executable, "-I", "-X", "utf8", str(TOOLS / tool), *args], cwd=BASE, env=env(**over),
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
        sec = time.perf_counter() - t0
        out = p.stdout + p.stderr
        m = SUMMARY.findall(out)
        nums = tuple(map(int, m[-1])) if m else None
        marks = {x.name for x in MARK.iterdir()}
        left = [x.name for x in TMP.iterdir() if x.name.startswith(("snip_", "nb_"))]
        return p.returncode, nums, marks, left, out, sec

    def expect(name, res, code, nums, marks=None, text=(), keep_left=False):
        rc, got, mk, left, out, sec = res
        detail = f"종료 {rc}, 요약 {got}, 표시 {sorted(mk)}, 임시 {left}, {sec:.1f}s\n{out[-2500:]}"
        check(f"{name}: 종료 코드 {code}", rc == code, detail)
        check(f"{name}: 요약 {nums}", got == nums, detail)
        if got:
            n, r, s, ok, f = got
            check(f"{name}: 항등식(발견=실행+건너뜀, 실행=통과+실패)", n == r + s and r == ok + f, detail)
        if marks is not None:
            check(f"{name}: 실행된 것 {sorted(marks)}", mk == set(marks), detail)
        for t in text:
            check(f"{name}: 출력에 {t!r}", t in out, detail)
        if not keep_left:
            check(f"{name}: 임시 작업 폴더 정리", not left, detail)

    nb_args = ["--root", str(NB), "--content", str(CONTENT), "--resources", str(DECL)]
    md = lambda stem: str(CONTENT / f"{stem}.md")

    # ── check_snippets.py ──
    make_resources()
    expect("원고 a 자원 있음", run(SNIP, [md("ch90_자원있음"), "--resources", str(DECL)]), 0, (1, 1, 0, 1, 0), {"snip_ch90"})
    make_resources(data=False)
    expect("원고 b 자원 없음", run(SNIP, [md("ch90_자원있음"), "--resources", str(DECL)]), 0, (1, 0, 1, 0, 0), set(),
           ["없는 자원 fake-data", "!!! 건너뜀"])
    expect("원고 c --require-resources", run(SNIP, [md("ch90_자원있음"), "--resources", str(DECL), "--require-resources"]),
           1, (1, 0, 1, 0, 0), set())
    expect("원고 c EDU_REQUIRE_RESOURCES=1", run(SNIP, [md("ch90_자원있음"), "--resources", str(DECL)],
                                                 EDU_REQUIRE_RESOURCES="1"), 1, (1, 0, 1, 0, 0), set())
    make_resources()
    expect("원고 HF_HOME/hub 경로", run(SNIP, [md("ch90_자원있음"), "--resources", str(DECL)],
                                       HF_HUB_CACHE=None, HF_HOME=str(BASE)), 0, (1, 0, 1, 0, 0), set(),
           ["없는 자원 fake-hf"])        # BASE/hub 아래엔 모델 폴더가 없다
    make_resources(hf_root=BASE / "hub")
    expect("원고 HF_HOME/hub 경로(있음)", run(SNIP, [md("ch90_자원있음"), "--resources", str(DECL)],
                                           HF_HUB_CACHE=None, HF_HOME=str(BASE)), 0, (1, 1, 0, 1, 0), {"snip_ch90"})
    expect("원고 자원 선언 없는 장, EDU_DATA_DIR 기본값", run(SNIP, [md("ch91_자원선언없음"), "--resources", str(DECL)],
                                                     EDU_DATA_DIR=None), 0, (1, 1, 0, 1, 0))
    expect("원고 EDU_DATA_DIR 빈 문자열은 기본값", run(SNIP, [md("ch91_자원선언없음"), "--resources", str(DECL)],
                                                  EDU_DATA_DIR=""), 0, (1, 1, 0, 1, 0))
    expect("원고 불일치는 실패", run(SNIP, [md("ch93_불일치"), "--resources", str(DECL)]), 1, (1, 1, 0, 0, 1))
    expect("원고 선언 안 된 id는 오류", run(SNIP, [md("ch92_선언안된자원"), "--resources", str(DECL)]), 1, (1, 0, 1, 0, 0),
           set(), ["선언되지 않은 자원 id: no-such-id"])

    # ── run_notebooks.py ──
    make_resources()
    expect("노트북 a 자원 있음", run(NBT, ["ch90", "--expect", "2", *nb_args]), 0, (2, 2, 0, 2, 0),
           {"sol_ch90", "prob_ch90"})
    make_resources(hf=False)
    # ch90 자원 없음·ch92 선언 오류는 건너뜀, ch91은 실행·통과, ch94 해설은 실행·실패
    expect("노트북 b·e 섞인 경우(문제·해설 함께 건너뜀)", run(NBT, ["ch9", "--expect", "7", *nb_args]), 1, (7, 3, 4, 2, 1),
           {"sol_ch91", "prob_ch91"},
           ["[해설 건너뜀] ch90_자원있음.ipynb: 없는 자원 fake-hf", "[문제 건너뜀] ch90_자원있음.ipynb: 없는 자원 fake-hf",
            "선언되지 않은 자원 id: no-such-id", "[해설 실패] ch94_해설오류.ipynb"])
    expect("노트북 b 건너뜀만 있으면 0", run(NBT, ["ch90", "--expect", "2", *nb_args]), 0, (2, 0, 2, 0, 0), set(),
           ["!!! 건너뜀 2개"])
    expect("노트북 c --require-resources", run(NBT, ["ch90", "--expect", "2", *nb_args, "--require-resources"]),
           1, (2, 0, 2, 0, 0), set())
    expect("노트북 d --expect 불일치(건너뛸 파일도 센다)", run(NBT, ["ch90", "--expect", "1", *nb_args]), 1, (2, 0, 2, 0, 0),
           set(), ["[파일 수 이상]"])
    make_resources()
    expect("노트북 d --expect 불일치(자원 있음, 실행 안 함)", run(NBT, ["ch90", "--expect", "3", *nb_args]), 1,
           (2, 0, 2, 0, 0), set(), ["[파일 수 이상]"])
    # 과목(J1): --root·--content 없이 없는 과목을 고르면 실행 전에 멈춘다(조용히 성공하지 않는다)
    expect("노트북 없는 과목(EDU_SUBJECT)", run(NBT, ["ch90"], EDU_SUBJECT="zz-none"), 1, None, set(),
           ["[과목 없음] EDU_SUBJECT=zz-none: content/zz-none 폴더가 없다"])

    # ── 캐시 위치·hf 완결성 규칙: 두 도구에 같은 경우를 돌려 같은 판정인지 본다 ──
    def both(name, present, missing_id="fake-hf", **over):
        snip = run(SNIP, [md("ch90_자원있음"), "--resources", str(DECL)], **over)
        nb = run(NBT, ["ch90", "--expect", "2", *nb_args], **over)
        if present:
            expect(f"원고 {name}", snip, 0, (1, 1, 0, 1, 0), {"snip_ch90"})
            expect(f"노트북 {name}", nb, 0, (2, 2, 0, 2, 0), {"sol_ch90", "prob_ch90"})
        else:
            expect(f"원고 {name}", snip, 0, (1, 0, 1, 0, 0), set(), [f"없는 자원 {missing_id}"])
            expect(f"노트북 {name}", nb, 0, (2, 0, 2, 0, 0), set(), [f"없는 자원 {missing_id}"])

    make_resources(snapshot=None)
    both("빈 snapshots는 없음", False)
    shutil.rmtree(HF / "models--org--model" / "snapshots")
    both("snapshots 폴더 없음(모델 폴더만)은 없음", False)
    write_decl(revision="abc123")
    make_resources(snapshot="abc123")
    both("revision 일치는 있음", True)
    make_resources(snapshot="other999")
    both("revision 불일치는 없음", False)
    write_decl()
    make_resources(hf_root=BASE / "old_hf")
    both("옛 이름 HUGGINGFACE_HUB_CACHE", True, HF_HUB_CACHE=None, HUGGINGFACE_HUB_CACHE=str(BASE / "old_hf"))
    both("HF_HUB_CACHE가 옛 이름보다 앞섬", False, HUGGINGFACE_HUB_CACHE=str(BASE / "old_hf"))
    make_resources(hf_root=BASE / "xdg" / "huggingface" / "hub", torch_root=BASE / "xdg" / "torch")
    both("XDG_CACHE_HOME(hf·torch)", True, HF_HUB_CACHE=None, TORCH_HOME=None, XDG_CACHE_HOME=str(BASE / "xdg"))
    both("HF_HOME이 XDG보다 앞섬", False, HF_HUB_CACHE=None, TORCH_HOME=None, XDG_CACHE_HOME=str(BASE / "xdg"),
         HF_HOME=str(BASE / "nothing"))
    both("TORCH_HOME이 XDG보다 앞섬", False, "fake-torch", HF_HUB_CACHE=None, TORCH_HOME=str(BASE / "nothing"),
         XDG_CACHE_HOME=str(BASE / "xdg"))

    # ── 환경 변수 해석(TOOL-02): 빈 문자열·상대 경로·expandvars·expanduser ──
    make_resources(hf_root=BASE, torch_root=BASE)           # 작업 폴더(BASE) 바로 아래
    both("빈 문자열 HF_HUB_CACHE·TORCH_HOME은 설정된 값(현재 폴더)", True, HF_HUB_CACHE="", TORCH_HOME="",
         HUGGINGFACE_HUB_CACHE=str(BASE / "old_hf"))
    make_resources()
    both("상대 경로는 시작 폴더 기준 절대 경로로 확정해 넘김", True, HF_HUB_CACHE="hf", TORCH_HOME="torch", EDU_DATA_DIR="data")
    both("expandvars(HF_HUB_CACHE·EDU_DATA_DIR)", True, HF_HUB_CACHE="${SELFTEST_BASE}/hf",
         EDU_DATA_DIR="%SELFTEST_BASE%/data")
    both("torch는 expandvars를 하지 않는다(라이브러리와 같게)", False, "fake-torch", TORCH_HOME="${SELFTEST_BASE}/torch")
    make_resources(hf_root=BASE / "hfu")
    both("expanduser(~)", True, HF_HUB_CACHE="~/hfu", USERPROFILE=str(BASE), HOME=str(BASE))

    # ── 프런트매터 형식(TOOL-01): 두 도구 모두 선언 오류(건너뜀 + 종료 1) ──
    make_resources()
    for stem, why in (("ch80_닫힘없음", "닫는 --- 줄이 없다"), ("ch81_YAML오류", "YAML 해석 실패"),
                      ("ch82_null", "resources는 비지 않은 문자열 목록"), ("ch83_숫자항목", "resources는 비지 않은 문자열 목록"),
                      ("ch84_문자열", "resources는 비지 않은 문자열 목록"),
                      ("ch88_본문null", "값이 null이다"), ("ch89_본문물결", "값이 null이다")):
        expect(f"원고 프런트매터 {stem}", run(SNIP, [md(stem), "--resources", str(DECL)]), 1, (1, 0, 1, 0, 0), set(),
               ["[자원 선언 오류]", why, "자원 선언 오류"])
        expect(f"노트북 프런트매터 {stem}", run(NBT, [stem[:4], "--expect", "2", *nb_args]), 1, (2, 0, 2, 0, 0), set(),
               ["[자원 선언 오류]", why, "[해설 건너뜀]", "[문제 건너뜀]"])
    expect("원고 프런트매터 없음은 선언 없음", run(SNIP, [md("ch85_프런트매터없음"), "--resources", str(DECL)]), 0,
           (1, 1, 0, 1, 0))
    expect("노트북 프런트매터 없음은 선언 없음", run(NBT, ["ch85", "--expect", "2", *nb_args]), 0, (2, 2, 0, 2, 0),
           {"sol_ch85", "prob_ch85"})
    expect("원고 프런트매터 본문이 완전히 비면 선언 없음", run(SNIP, [md("ch79_빈본문"), "--resources", str(DECL)]), 0,
           (1, 1, 0, 1, 0))
    expect("노트북 프런트매터 본문이 완전히 비면 선언 없음", run(NBT, ["ch79", "--expect", "2", *nb_args]), 0, (2, 2, 0, 2, 0),
           {"sol_ch79", "prob_ch79"})

    # ── 자원 선언 검증(TOOL-07): 두 도구 모두 선언 오류 ──
    for name, kw in (("dataset 절대 경로", {"data_check": "/abs/raw"}),
                     ("dataset 드라이브 문자", {"data_check": "C:/x/raw"}),
                     ("dataset UNC", {"data_check": "\\\\server\\share\\raw"}),
                     ("dataset .. 조각", {"data_check": "FAKE/../../raw"}),
                     ("dataset 역슬래시", {"data_check": "FAKE\\raw"}),
                     ("torch 상위 폴더", {"torch_check": "../w.pth"}),
                     ("torch 드라이브 문자", {"torch_check": "D:w.pth"}),
                     ("hf 한 토막", {"hf_check": "model"}),
                     ("hf 세 토막", {"hf_check": "org/model/x"}),
                     ("hf ..", {"hf_check": "../model"}),
                     ("hf 역슬래시", {"hf_check": "org\\model"}),
                     ("hf revision ..", {"revision": ".."}),
                     ("hf revision 슬래시", {"revision": "abc/def"}),
                     ("hf revision 절대 경로", {"revision": "/abc123"})):
        write_decl(**kw)
        expect(f"원고 선언 검증 {name}", run(SNIP, [md("ch90_자원있음"), "--resources", str(DECL)]), 1, (1, 0, 1, 0, 0),
               set(), ["잘못된 자원 선언"])
        expect(f"노트북 선언 검증 {name}", run(NBT, ["ch90", "--expect", "2", *nb_args]), 1, (2, 0, 2, 0, 0),
               set(), ["잘못된 자원 선언"])
    write_decl()

    # 두 도구의 자원 함수 구간이 글자 그대로 같은지, 허용 루트 확인 함수가 맞게 판정하는지
    blocks = []
    for tool in (SNIP, NBT):
        src = (TOOLS / tool).read_text(encoding="utf-8")
        blocks.append(src[src.index("KINDS = ("):src.index("\ndef report(")])
    check("두 도구의 자원 확인 함수가 같다", blocks[0] == blocks[1])
    ns = {}
    exec("import os, re, shutil, time, yaml\nfrom pathlib import Path\n" + blocks[0], ns)
    inside = ns["inside"]
    check("허용 루트 안", inside(BASE / "r", BASE / "r" / "a" / "b"))
    check("허용 루트 밖(..)", not inside(BASE / "r", BASE / "r" / ".." / "x"))
    check("허용 루트 밖(이름만 비슷)", not inside(BASE / "r", BASE / "r2" / "x"))
    check("허용 루트 자체는 안이 아님", not inside(BASE / "r", BASE / "r"))

    # ── SystemExit·KeyboardInterrupt도 블록 실패로 세고 계속(TOOL-05) ──
    expect("원고 sys.exit·KeyboardInterrupt", run(SNIP, [md("ch86_종료블록"), "--resources", str(DECL)]), 1,
           (1, 1, 0, 0, 1), None, ["SystemExit: 3", "KeyboardInterrupt", "[실행] 블록 2", "실패·불일치 2개"])

    # ── 임시 폴더를 못 지울 때: 3회 재시도 후 경고, 종료 코드는 그대로(TOOL-06) ──
    if os.name == "nt":
        res = run(SNIP, [md("ch87_잠금"), "--resources", str(DECL)])
        expect("원고 잠긴 임시 폴더", res, 0, (1, 1, 0, 1, 0), None, ["[임시 폴더 남음]", "[경고]"], keep_left=True)
        check("원고 잠긴 임시 폴더: 남은 폴더 1개", len(res[3]) == 1, str(res[3]))
        check("원고 잠긴 임시 폴더: 재시도 대기(1.5초 이상)", res[5] >= 1.5, f"{res[5]:.2f}s")
        for x in TMP.iterdir():                 # 프로세스가 끝나 잠금이 풀렸으니 지운다
            shutil.rmtree(x, ignore_errors=True)
    else:
        print("건너뜀  잠긴 임시 폴더 시험(윈도 전용)")
finally:
    shutil.rmtree(BASE, ignore_errors=True)

check("시험 임시 폴더 삭제", not BASE.exists(), str(BASE))
bad = results.count(False)
print(f"\n자원 계약 시험 {len(results)}개 중 통과 {len(results) - bad}, 실패 {bad}")
sys.exit(1 if bad else 0)
