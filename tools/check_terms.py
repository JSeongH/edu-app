"""용어 표기 검사(G1-2): content/<과목>/glossary.yaml 기준(과목마다 따로 둔다).

    python -I -X utf8 tools/check_terms.py            # 웹 변환을 마친 모든 장과 퀴즈
    EDU_SUBJECT=js python -I -X utf8 tools/check_terms.py   # 과목(기본 ai). content/<과목>이 없으면 멈춘다
"""
import os, re, sys
from pathlib import Path

import yaml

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


CONTENT = ROOT / "content" / subject()
GLOSSARY = CONTENT / "glossary.yaml"
if not GLOSSARY.is_file():
    sys.exit(f"[용어 사전 없음] {GLOSSARY.relative_to(ROOT).as_posix()} 파일이 없다(용어가 없으면 내용이 [] 인 파일을 둔다)")
terms = yaml.safe_load(GLOSSARY.read_text(encoding="utf-8")) or []


def prose(text):
    text = re.sub(r"^```.*?^```", "", text, flags=re.M | re.S)   # 코드 블록
    text = re.sub(r"`[^`\n]*`", "", text)                         # 인라인 코드
    return re.sub(r"https?://\S+", "", text)                      # URL


fails = 0
files = sorted(p for p in CONTENT.glob("ch*.md") if p.read_text(encoding="utf-8").startswith("---"))
texts = {p.name[:4]: prose(p.read_text(encoding="utf-8")) for p in files}
for q in sorted((CONTENT / "quiz").glob("ch*.yaml")):
    texts[q.stem] = texts.get(q.stem, "") + "\n" + prose(q.read_text(encoding="utf-8"))
for t in terms:
    for ch, text in texts.items():
        for bad in t.get("forbid", []):
            for m in re.finditer(re.escape(bad), text):
                fails += 1
                line = text[:m.start()].count("\n") + 1
                print(f"[금지 표기] {ch} {line}줄 '{bad}' → '{t['term']}'")
    ch = t.get("defined_in")
    if ch in texts and not re.search(rf"{re.escape(t['term'])}\**\s*\({re.escape(t['english'])}", texts[ch], re.I):
        fails += 1
        print(f"[정의 없음] {ch}에 '{t['term']}({t['english']}' 형태가 없다")
print(f"용어 {len(terms)}개, 장 {len(files)}개, 실패 {fails}건")
sys.exit(1 if fails else 0)
