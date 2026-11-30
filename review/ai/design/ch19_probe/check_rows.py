"""Check the ch19 19-2 reorganization (design ch19.md 4-2, PLAN-19-08).

    python -I -X utf8 review/ai/design/ch19_probe/check_rows.py

Checks
1. review/ai/design/ch19_rows.yaml has one entry per four-column selection-table row of ch01-ch18
   (| 상황 | 고를 것 | 이유 | 장 |), 85 rows, and every entry has >= 1 axis from the vocabulary.
2. Drift: each entry's situation text equals the current 상황 cell of that row in the chapter file.
3. Every body line of the tables in section 19-2 of the ch19 manuscript whose last header is "장"
   carries chapter numbers (e.g. "05", "06·09").
4. Coverage: for each axis, every chapter that has a row on that axis is cited in a 19-2 axis-table line
   whose first cell is that axis; "작업 절차" rows are covered by the work-order table (first header "단계").
5. Reverse: every chapter cited in an axis-table line has at least one row on that axis, and every chapter
   cited in the work-order table has at least one "작업 절차" row (allowed extras: ch01, the 9-10 entry
   point "방법", and ch19 itself).
Exit 1 on any failure.

Scope: this script checks presence and chapter attribution only. It does NOT check that the shortened
summary text keeps the meaning, conditions and results of the source rows. That is a human review step
(writer audit of all 19-2 lines against the source rows; then the independent manuscript review).
"""
import re
import sys
from pathlib import Path

import yaml

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[4]
CONTENT = ROOT / "content" / "ai"
ROWS = ROOT / "review" / "ai" / "design" / "ch19_rows.yaml"
AXES = {"데이터 종류", "라벨 양", "라벨 유무", "설명 필요성", "지연", "비용"}
PROCEDURE = "작업 절차"
EXPECTED = 85
HEADER = re.compile(r"^\|\s*상황\s*\|\s*고를 것\s*\|\s*이유\s*\|\s*장\s*\|")
CHAPTERS = re.compile(r"^\d{2}(·\d{2})*$")

fails = []


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def chapter_rows(ch):
    """상황 cells of the four-column selection tables in chapter ch, in order."""
    path = next(CONTENT.glob(f"ch{ch:02d}_*.md"))
    lines = path.read_text(encoding="utf-8").splitlines()
    out = []
    for i, line in enumerate(lines):
        if HEADER.match(line):
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                out.append(cells(lines[j])[0])
                j += 1
    return out


def section(text, num):
    m = re.search(rf"^## {re.escape(num)}\. .*?(?=^## |\Z)", text, re.M | re.S)
    return m.group(0) if m else ""


def tables(text):
    """(header cells, [body cells...]) for every markdown table in text."""
    lines, out, i = text.splitlines(), [], 0
    while i < len(lines):
        if lines[i].startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            head, body, j = cells(lines[i]), [], i + 2
            while j < len(lines) and lines[j].startswith("|"):
                body.append(cells(lines[j]))
                j += 1
            out.append((head, body))
            i = j
        else:
            i += 1
    return out


# 1-2. mapping file vs chapter files
entries = yaml.safe_load(ROWS.read_text(encoding="utf-8")) or []
if len(entries) != EXPECTED:
    fails.append(f"[rows] {len(entries)} entries, expected {EXPECTED}")
by_ch = {}
for e in entries:
    by_ch.setdefault(e["chapter"], []).append(e)
    axes = e.get("axes") or []
    if not axes:
        fails.append(f"[axis] ch{e['chapter']:02d} row {e['row']}: no axis")
    bad = [a for a in axes if a not in AXES | {PROCEDURE}]
    if bad:
        fails.append(f"[axis] ch{e['chapter']:02d} row {e['row']}: unknown axis {bad}")
total = 0
for ch in range(1, 19):
    current = chapter_rows(ch)
    total += len(current)
    mine = sorted(by_ch.get(ch, []), key=lambda e: e["row"])
    if [e["row"] for e in mine] != list(range(1, len(current) + 1)):
        fails.append(f"[drift] ch{ch:02d}: chapter has {len(current)} rows, mapping has rows {[e['row'] for e in mine]}")
        continue
    for e, now in zip(mine, current):
        if e["situation"] != now:
            fails.append(f"[drift] ch{ch:02d} row {e['row']}: mapping {e['situation']!r} != chapter {now!r}")
if total != EXPECTED:
    fails.append(f"[rows] chapters now have {total} rows, expected {EXPECTED}")

# 3-4. section 19-2 summary tables
ch19 = next(CONTENT.glob("ch19_*.md")).read_text(encoding="utf-8")
sec = section(ch19, "19-2")
if not sec:
    fails.append("[19-2] section not found")
cited = {}                                           # axis or PROCEDURE -> set of chapter numbers
lines = []                                           # (axis or PROCEDURE, chapter numbers, table row)
n_lines = 0
for head, body in tables(sec):
    if head[-1] != "장":
        continue
    kind = "procedure" if head[0] == "단계" else "axis" if head[0] == "축" else None
    for row in body:
        n_lines += 1
        chs = row[-1]
        if not CHAPTERS.match(chs):
            fails.append(f"[19-2] line without chapter numbers: {' | '.join(row)[:80]}")
            continue
        nums = {int(x) for x in chs.split("·")}
        if kind == "procedure":
            cited.setdefault(PROCEDURE, set()).update(nums)
            lines.append((PROCEDURE, nums, row))
        elif kind == "axis":
            if row[0] not in AXES:
                fails.append(f"[19-2] axis table first cell {row[0]!r} is not an axis")
            cited.setdefault(row[0], set()).update(nums)
            lines.append((row[0], nums, row))
if n_lines == 0:
    fails.append("[19-2] no summary table lines found")
need = {}
for e in entries:
    for a in e.get("axes") or []:
        need.setdefault(a, set()).add(e["chapter"])
# 5. reverse: a cited chapter must have a row on that axis (or be an allowed extra)
for a, nums, row in lines:
    allowed = need.get(a, set()) | ({1, 19} if a == PROCEDURE else {19})
    extra = sorted(nums - allowed)
    if extra:
        fails.append(f"[attribution] {a}: chapters {extra} have no row on this axis: {' | '.join(row)[:80]}")
for a, chs in sorted(need.items()):
    missing = sorted(chs - cited.get(a, set()))
    if missing:
        fails.append(f"[coverage] {a}: chapters {missing} have rows on this axis but no 19-2 line cites them")

counts = {a: len([e for e in entries if a in (e.get('axes') or [])]) for a in sorted(AXES | {PROCEDURE})}
print(f"rows {len(entries)} (chapters now {total}), 19-2 table lines {n_lines}, rows per axis {counts}")
for f in fails:
    print(f)
print("PASS" if not fails else f"FAIL {len(fails)}")
sys.exit(1 if fails else 0)
