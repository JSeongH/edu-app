"""원고의 코드 블록을 위에서부터 한 프로세스에서 차례로 실행하고, 바로 뒤 출력 블록과 대조한다.

    python -I -X utf8 tools/check_snippets.py content/ai/ch04_학습이란_선형_회귀를_직접.md

작성 PC가 아닌 곳(CI 등)에서는 EDU_SKIP_PC=1 로 실행한다. 그러면 pc·text 블록은 대조하지 않고
앞 python 블록이 오류 없이 실행되어 출력이 비어 있지 않은지만 본다(docs/02_품질기준.md G2-1).

- ```python      실행한다.
- ```python norun 실행하지 않는다(미실행 표시용). 앞 블록의 출력과 이어지지 않게 끊는다.
- ```output      바로 앞 python 블록의 출력과 정확히 같아야 한다(앞뒤 공백 무시).
- ```text        이 PC의 모델 출력(LLM처럼 모델·버전에 따라 달라질 수 있는 것). 이 PC에서는 정확히 같아야 한다.
- ```pc          이 PC 환경 값(버전·GPU 등). 이 PC에서는 정확히 같아야 한다.
- ```bash        터미널 명령. 실행하지 않고 보여 주기만 한다. 앞 블록의 출력과 이어지지 않게 끊는다.
- ```sample      시간처럼 실행마다 달라지는 출력. 대조하지 않고 실제 출력만 보여 준다.
그 밖의 태그, 짝 없는 출력 블록, 실행 블록 0개는 실패로 센다.
작업 폴더는 임시 폴더라서 A-3 cached 같은 파일이 원고 폴더에 남지 않는다.
노트북 커널처럼 작업 폴더를 import 경로에 넣는다(09장 car_features.py).
"""
import contextlib, io, os, re, sys, tempfile, time, traceback
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"          # 검증 중 내려받기 금지
sys.stdout.reconfigure(encoding="utf-8")

src = Path(sys.argv[1]).resolve()
blocks = re.findall(r"^```([^\n]*)\n(.*?)^```\s*$", src.read_text(encoding="utf-8"), re.M | re.S)
os.chdir(tempfile.mkdtemp(prefix="snip_"))
sys.path.insert(0, os.getcwd())             # 노트북처럼 작업 폴더의 .py를 import할 수 있게(09장)

ns, fails, n_run, last_out = {"__name__": "__snippet__"}, 0, 0, None
SKIP_PC = os.environ.get("EDU_SKIP_PC") == "1"
count = {"output 대조": 0, "pc 대조": 0, "pc 생략": 0, "sample(대조 안 함)": 0, "미실행(bash·norun)": 0}


def fail(msg):
    global fails
    fails += 1
    print(msg)


for i, (info, body) in enumerate(blocks):
    info = info.strip()
    if info == "python":
        n_run += 1
        buf, t0 = io.StringIO(), time.perf_counter()
        try:
            with contextlib.redirect_stdout(buf):
                exec(compile(body, f"<block {i}>", "exec"), ns)
        except Exception:
            fail(f"[실패] 블록 {i}\n{body[:200]}\n{traceback.format_exc()}")
        last_out = buf.getvalue()
        print(f"[실행] 블록 {i} ({time.perf_counter() - t0:.1f}s)")
    elif info in ("python norun", "bash"):
        count["미실행(bash·norun)"] += 1
        last_out = None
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
    else:
        fail(f"[알 수 없는 태그] 블록 {i}: {info!r}")
if n_run == 0:
    fail("[실패] 실행한 python 블록이 없음")
print(f"\n실행 {n_run}개, " + ", ".join(f"{k} {v}개" for k, v in count.items()) + f", 실패·불일치 {fails}개")
sys.exit(1 if fails else 0)
