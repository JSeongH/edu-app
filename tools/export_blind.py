"""퀴즈 격리 풀이 준비(03_작업절차 4-5): 정답·해설·근거를 뺀 문제지와 원고 사본을 저장소 밖 임시 폴더에 둔다.

    python -I -X utf8 tools/export_blind.py ch04      → 만든 폴더 경로를 출력
    EDU_SUBJECT=js python -I -X utf8 tools/export_blind.py ch04   # 과목(기본 ai). content/<과목>이 없으면 멈춘다

허용 필드만 내보낸다: id, type, prompt, code, choices. 풀이가 끝나면 폴더를 지운다.
"""
import os, random, re, sys, tempfile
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
ch = sys.argv[1]
items = yaml.safe_load((CONTENT / "quiz" / f"{ch}.yaml").read_text(encoding="utf-8"))
blind = [{k: q[k] for k in ("id", "type", "prompt", "code", "choices") if q.get(k) is not None} for q in items]
random.Random(ch).shuffle(blind)                     # 원고 순서로 풀지 않게 섞는다(시드 고정)
out = Path(tempfile.mkdtemp(prefix=f"edu-blind-{ch}-"))
(out / "quiz.yaml").write_text(yaml.safe_dump(blind, allow_unicode=True, sort_keys=False), encoding="utf-8")
src = next(CONTENT.glob(f"{ch}_*.md"))
(out / "원고.md").write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
print(out)
