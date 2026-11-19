"""그림 검사(G7-3): 원고의 그림마다 대체 텍스트·"그림 설명"·라이트/다크 두 벌이 있는지 본다.

    python -I -X utf8 tools/check_figures.py              # 웹 변환을 마친 모든 장
    EDU_SUBJECT=js python -I -X utf8 tools/check_figures.py ch06   # 과목(기본 ai). content/<과목>이 없으면 멈춘다

- 그림 줄 ![대체 텍스트](…/이름.png|svg): 대체 텍스트가 비지 않았고, 다음 글 줄이 "그림 설명."으로 시작한다(굵은 표기도 허용)
- site/public/figures/<과목>/이름.{light,dark}.svg가 둘 다 있다. ::interactive의 fallback 그림도 같다
- figures/<과목>/*.svg(손으로 쓴 원본)가 있으면 tools/build_svg_figures.mjs --check로 두 벌이 원본과 맞는지 본다
"""
import os, re, shutil, subprocess, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]


def subject():
    """과목(J1): 환경 변수 EDU_SUBJECT, 기본 ai. 이름이 이상하거나 content/<과목>이 없으면 멈춘다."""
    s = os.environ.get("EDU_SUBJECT") or "ai"
    if not re.fullmatch(r"[a-z][a-z0-9_-]*", s):
        sys.exit(f"[과목 오류] EDU_SUBJECT={s!r}: 과목 이름은 영문 소문자·숫자·-·_만 쓴다")
    if not (ROOT / "content" / s).is_dir():
        sys.exit(f"[과목 없음] EDU_SUBJECT={s}: content/{s} 폴더가 없다")
    return s


SUBJECT = subject()
CONTENT = ROOT / "content" / SUBJECT
OUT = ROOT / "site" / "public" / "figures" / SUBJECT
SRC = ROOT / "figures" / SUBJECT
IMAGE = re.compile(r"^!\[(.*)\]\((\S+?)\)\s*$")
INTERACTIVE = re.compile(r'^::interactive\{.*\bfallback="([^"]*)"')
DESCRIPTION = re.compile(r"^(?:\*\*그림 설명\.\*\*|그림 설명\.)\s+\S")
fails = 0


def bad(msg):
    global fails
    fails += 1
    print(msg)


def pair(where, name):
    for t in ("light", "dark"):
        if not (OUT / f"{name}.{t}.svg").is_file():
            bad(f"[그림 없음] {where}: site/public/figures/{SUBJECT}/{name}.{t}.svg")


args = [a for a in sys.argv[1:] if not a.startswith("--")]
files = sorted(p for p in CONTENT.glob("ch*.md") if p.read_text(encoding="utf-8").startswith("---")
               and (not args or any(p.name.startswith(a) for a in args)))
n_fig = 0
for p in files:
    lines = p.read_text(encoding="utf-8").splitlines()
    fence = False
    for i, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            fence = not fence
        if fence:
            continue
        where = f"{p.name[:4]} {i + 1}줄"
        m = IMAGE.match(line)
        if m:
            n_fig += 1
            alt, url = m.group(1).strip(), m.group(2)
            if not alt:
                bad(f"[대체 텍스트 없음] {where}: ![](…)의 [ ] 안에 그림이 말하는 내용을 한 문장으로 쓴다")
            nxt = next((l for l in lines[i + 1:] if l.strip()), "")
            if not DESCRIPTION.match(nxt):
                bad(f"[그림 설명 없음] {where}: 그림 바로 다음 문단은 '그림 설명.'으로 시작한다")
            pair(where, Path(url).stem)
        m = INTERACTIVE.match(line)
        if m:
            pair(where + " (interactive fallback)", m.group(1))

svgs = sorted(SRC.glob("*.svg")) if SRC.is_dir() else []
if svgs:
    node = shutil.which("node")
    if not node:
        sys.exit("[node 없음] SVG 원본 확인에는 PATH의 node가 필요하다")
    r = subprocess.run([node, str(ROOT / "tools" / "build_svg_figures.mjs"), "--check"], capture_output=True, text=True,
                       encoding="utf-8", env={**os.environ, "EDU_SUBJECT": SUBJECT})
    print(r.stdout.strip())
    if r.returncode != 0:
        bad(f"[SVG 원본] figures/{SUBJECT}/*.svg 확인 실패{(': ' + r.stderr.strip()) if r.stderr.strip() else ''}")
print(f"장 {len(files)}개, 그림 {n_fig}개, SVG 원본 {len(svgs)}개, 실패 {fails}건")
sys.exit(1 if fails else 0)
