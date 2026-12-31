"""실험실 출력 대조(작성 환경 전용): 원고의 ```lab 블록을 실험 스크립트를 다시 돌린 결과와 맞춘다.

    python3.12 -I -X utf8 tools/check_lab.py content/netsec/ch03_TCP와_UDP.md
    python3.12 -I -X utf8 tools/check_lab.py content/netsec/ch03_TCP와_UDP.md --show   # 대조하지 않고 실제 출력만 보인다

- 스크립트: tools/lab/<과목>/chNN/run.sh. 저장소 루트를 기준으로 bash로 실행하고, 작업 폴더는 스크립트 폴더다.
- 스크립트는 원고의 lab 블록 순서대로 `@@lab 1`, `@@lab 2` … 줄을 찍고 그 아래에 해당 출력을 낸다.
  표시 줄 사이의 출력이 원고의 k번째 lab 블록과 같아야 한다(앞뒤 빈 줄 무시, 줄 끝 공백 무시).
- 스크립트는 시작할 때 자기 실험망을 만들고 끝날 때(실패해도) 지운다. 실험망 이름과 서브넷은 장마다 다르게 둔다.
- docker 명령이 없거나 데몬에 닿지 않으면 건너뛴다. 건너뜀은 통과가 아니다(요약에 표시, 종료 코드 0).
  EDU_REQUIRE_LAB=1이면 건너뜀도 실패로 본다.
- lab 블록이 있는데 스크립트가 없으면 실패다. lab 블록이 없으면 검사할 것이 없으므로 통과로 센다.
"""
import os, re, shutil, subprocess, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]


def norm(t):
    lines = [l.rstrip() for l in t.strip("\n").splitlines()]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


def summary(ran, skipped, passed, failed, require):
    print(f"발견 1 · 실행 {ran} · 건너뜀 {skipped} · 통과 {passed} · 실패 {failed}")
    if skipped:
        print("!!! 건너뜀은 통과가 아니다(Docker 없음)")
    return 1 if failed or (skipped and require) else 0


args = sys.argv[1:]
show = "--show" in args
if show:
    args.remove("--show")
src = Path(args[0]).resolve()
subject, chapter = src.parent.name, src.name[:4]
text = src.read_text(encoding="utf-8")
labs = [b for tag, b in re.findall(r"^```([^\n]*)\n(.*?)^```\s*$", text, re.M | re.S) if tag.strip() == "lab"]
require = os.environ.get("EDU_REQUIRE_LAB") == "1"
script = ROOT / "tools" / "lab" / subject / chapter / "run.sh"
if not labs:
    print(f"[통과] {src.name}: lab 블록 없음")
    sys.exit(summary(1, 0, 1, 0, require))
if not script.is_file():
    print(f"[실패] lab 블록 {len(labs)}개가 있는데 {script.relative_to(ROOT).as_posix()}가 없다")
    sys.exit(summary(1, 0, 0, 1, require))
if not shutil.which("docker") or subprocess.run(["docker", "info"], capture_output=True).returncode != 0:
    print(f"[건너뜀] {src.name}: Docker에 닿지 않는다")
    sys.exit(summary(0, 1, 0, 0, require))

r = subprocess.run(["bash", str(script)], cwd=script.parent, capture_output=True, text=True, timeout=1800)
out = r.stdout
if r.returncode != 0:
    print(f"[실패] run.sh 종료 코드 {r.returncode}\n--- stderr\n{r.stderr[-3000:]}")
    sys.exit(summary(1, 0, 0, 1, require))
parts = re.split(r"^@@lab (\d+)\s*$", out, flags=re.M)
got = {int(parts[i]): parts[i + 1] for i in range(1, len(parts) - 1, 2)}
fails = 0
for k, body in enumerate(labs, 1):
    if show:
        print(f"--- lab {k} 실제\n{norm(got.get(k, '(없음)'))}")
        continue
    if k not in got:
        fails += 1
        print(f"[없음] lab {k}: 스크립트가 @@lab {k}를 찍지 않았다")
    elif norm(got[k]) != norm(body):
        fails += 1
        print(f"[불일치] lab {k}\n--- 원고\n{norm(body)}\n--- 실제\n{norm(got[k])}")
extra = sorted(set(got) - set(range(1, len(labs) + 1)))
if extra and not show:
    fails += 1
    print(f"[남음] 원고에 없는 lab 번호: {extra}")
print(f"{src.name}: lab 블록 {len(labs)}개, 불일치 {fails}개")
sys.exit(summary(1, 0, 0 if fails else 1, 1 if fails else 0, require))
