"""용어 표기 검사(G1-2): content/glossary.yaml 기준.

    python -I -X utf8 tools/check_terms.py            # 웹 변환을 마친 모든 장과 퀴즈
"""
import re, sys
from pathlib import Path

import yaml

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content" / "ai"
terms = yaml.safe_load((ROOT / "content" / "glossary.yaml").read_text(encoding="utf-8"))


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
