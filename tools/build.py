"""notebooks/ai/steps/chNN_*.py의 셀 정의로 site/public/notebooks/ai/{문제,해설}/ 노트북을 만든다.

    python -I -X utf8 tools/build.py            # 전부
    python -I -X utf8 tools/build.py ch00       # 이름이 ch00으로 시작하는 것만
    python -I -X utf8 tools/build.py ch00 --steps <폴더> --out <폴더>

셀 id는 "{장}-{순번}"으로 고정한다. 같은 원본이면 몇 번을 만들어도 같은 파일이 나온다(G2-3).

셀 종류 (steps/chNN_*.py 의 CELLS 리스트):
  ("md", 텍스트)                 두 노트북 공통 설명
  ("run", 코드)                  두 노트북 공통 "실행만 하세요" 코드(데이터 준비, 점검)
  ("todo", 문제코드, 정답코드)    문제지에는 문제코드, 해설에는 정답코드
  ("sol", 텍스트)                해설에만 들어가는 설명
노트북을 직접 고치지 말고 steps 파일을 고친 뒤 다시 만든다.
"""
import importlib.util, sys
from pathlib import Path

import nbformat as nbf

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
STEPS = ROOT / "notebooks" / "ai" / "steps"
OUT = ROOT / "site" / "public" / "notebooks" / "ai"


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fix_ids(nb, chapter):
    for i, c in enumerate(nb.cells):
        c["id"] = f"{chapter}-{i:03d}"
    return nb


def notebook(cells, answer):
    nb = nbf.v4.new_notebook()
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    for cell in cells:
        kind = cell[0]
        if kind == "md":
            nb.cells.append(nbf.v4.new_markdown_cell(cell[1].strip()))
        elif kind == "run":
            nb.cells.append(nbf.v4.new_code_cell("# 실행만 하세요\n" + cell[1].strip()))
        elif kind == "todo":
            code = cell[2] if answer else cell[1]
            nb.cells.append(nbf.v4.new_code_cell(("# 정답\n" if answer else "# 작성하세요\n") + code.strip()))
        elif kind == "sol":
            if answer:
                body = "\n".join("> " + l for l in cell[1].strip().splitlines())
                nb.cells.append(nbf.v4.new_markdown_cell("> **해설**\n>\n" + body))
        else:
            raise ValueError(kind)
    return nb


def main(prefix=""):
    for d in ("문제", "해설"):
        (OUT / d).mkdir(parents=True, exist_ok=True)
    for path in sorted(STEPS.glob(f"{prefix}*.py")):
        if not path.stem.startswith("ch"):
            continue
        step = load(path)
        name = path.stem + ".ipynb"
        ch = path.stem[:4]
        nbf.write(fix_ids(notebook(step.CELLS, False), ch), OUT / "문제" / name)
        nbf.write(fix_ids(notebook(step.CELLS, True), ch), OUT / "해설" / name)
        print("built", name, len(step.CELLS), "cells")


if __name__ == "__main__":
    args = sys.argv[1:]
    for flag in ("--steps", "--out"):
        if flag in args:
            i = args.index(flag)
            globals()["STEPS" if flag == "--steps" else "OUT"] = Path(args[i + 1])
            del args[i:i + 2]
    main(args[0] if args else "")
