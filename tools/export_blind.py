"""퀴즈 격리 풀이 준비(03_작업절차 4-5): 정답·해설·근거를 뺀 문제지와 원고 사본을 저장소 밖 임시 폴더에 둔다.

    python -I -X utf8 tools/export_blind.py ch04      → 만든 폴더 경로를 출력

허용 필드만 내보낸다: id, type, prompt, code, choices. 풀이가 끝나면 폴더를 지운다.
"""
import random, sys, tempfile
from pathlib import Path

import yaml

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
ch = sys.argv[1]
items = yaml.safe_load((ROOT / "content" / "ai" / "quiz" / f"{ch}.yaml").read_text(encoding="utf-8"))
blind = [{k: q[k] for k in ("id", "type", "prompt", "code", "choices") if q.get(k) is not None} for q in items]
random.Random(ch).shuffle(blind)                     # 원고 순서로 풀지 않게 섞는다(시드 고정)
out = Path(tempfile.mkdtemp(prefix=f"edu-blind-{ch}-"))
(out / "quiz.yaml").write_text(yaml.safe_dump(blind, allow_unicode=True, sort_keys=False), encoding="utf-8")
src = next((ROOT / "content" / "ai").glob(f"{ch}_*.md"))
(out / "원고.md").write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
print(out)
