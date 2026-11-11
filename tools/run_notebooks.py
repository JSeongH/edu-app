"""실습 노트북 검증: 해설은 오류 없이 끝까지, 문제지는 빈칸 상태에서 점검 셀이 실패하는지 본다.

    python -I -X utf8 tools/run_notebooks.py ch00
    python -I -X utf8 tools/run_notebooks.py "" --expect 24     # 전부, 문제·해설 합계가 24개가 아니면 실패
    python -I -X utf8 tools/run_notebooks.py ch00 --root <폴더>  # 기본: site/public/notebooks/ai

- 해설: 모든 셀 실행, 오류 0이어야 통과. 걸린 시간을 출력한다(3-1 CPU 한도 확인용).
- 문제: 오류가 나도 계속 실행(allow_errors). "작성하세요" 셀마다 바로 다음 코드 셀(점검)이 실패하고,
  첫 빈칸 전 준비 셀은 오류가 없어야 정상(빈칸인데 통과하면 점검이 허술하다는 뜻).
노트북 파일은 고치지 않는다(실행 결과를 저장하지 않음). 작업 폴더는 임시 폴더.
"""
import os, sys, tempfile, time
from pathlib import Path

import nbformat as nbf
from nbclient import NotebookClient

os.environ["HF_HUB_OFFLINE"] = "1"
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1] / "site" / "public" / "notebooks" / "ai"


def run(path, allow_errors):
    nb = nbf.read(path, as_version=4)
    t0 = time.perf_counter()
    NotebookClient(nb, timeout=600, kernel_name="python3", allow_errors=allow_errors,
                   resources={"metadata": {"path": tempfile.mkdtemp(prefix="nb_")}}).execute()
    errors = [i for i, c in enumerate(nb.cells) if c.cell_type == "code"
              and any(o.get("output_type") == "error" for o in c.get("outputs", []))]
    return time.perf_counter() - t0, errors, nb


def main(prefix, expect=None):
    bad = 0
    found = len(list((ROOT / "해설").glob(f"{prefix}*.ipynb"))) + len(list((ROOT / "문제").glob(f"{prefix}*.ipynb")))
    if found == 0 or (expect is not None and found != expect):
        print(f"[파일 수 이상] {ROOT}에서 {found}개 (기대 {expect if expect is not None else '1개 이상'})")
        sys.exit(1)
    for path in sorted((ROOT / "해설").glob(f"{prefix}*.ipynb")):
        try:
            sec, errors, _ = run(path, allow_errors=False)
            print(f"[해설 통과] {path.name} {sec:.1f}s")
        except Exception as e:
            bad += 1
            print(f"[해설 실패] {path.name}\n{str(e)[-1500:]}")
    for path in sorted((ROOT / "문제").glob(f"{prefix}*.ipynb")):
        sec, errors, nb = run(path, allow_errors=True)
        code = [i for i, c in enumerate(nb.cells) if c.cell_type == "code"]
        todo = [i for i in code if nb.cells[i].source.startswith("# 작성하세요")]
        checks = [next((j for j in code if j > i), None) for i in todo]   # 빈칸 바로 다음 코드 셀
        loose = [i for i, j in zip(todo, checks) if j not in errors]       # 빈칸인데 점검 통과
        setup = [i for i in errors if i < (todo[0] if todo else len(nb.cells))]  # 첫 빈칸 전 준비 셀 오류
        ok = not loose and not setup
        bad += not ok
        print(f"[문제 {'정상' if ok else '이상'}] {path.name} 빈칸 {len(todo)}개 중 점검 실패 "
              f"{len(todo) - len(loose)}개, 준비 셀 오류 {len(setup)}개, {sec:.1f}s")
        if loose:
            print("  빈칸인데 점검이 통과한 셀:", loose)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    args = sys.argv[1:]
    expect = None
    if "--root" in args:
        i = args.index("--root"); ROOT = Path(args[i + 1]); del args[i:i + 2]
    if "--expect" in args:
        i = args.index("--expect"); expect = int(args[i + 1]); del args[i:i + 2]
    main(args[0] if args else "", expect)
