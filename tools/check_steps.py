"""노트북 원본(steps) 사전 검사: nbformat·Jupyter 없이 CELLS를 한 프로세스에서 차례로 실행한다.

    python3.12 -I -X utf8 tools/check_steps.py notebooks/cs/steps/ch01_수와_진법.py

- 해설판: run 셀과 todo의 정답 코드를 순서대로 실행해 오류가 0이어야 한다.
- 문제판: run 셀과 todo의 문제 코드를 순서대로 실행한다. todo마다 바로 다음 run 셀(점검)이 실패해야 하고,
  첫 todo 앞의 run 셀은 오류가 없어야 한다(tools/run_notebooks.py와 같은 규칙).
- 정식 검사는 tools/build.py로 노트북을 만든 뒤 tools/run_notebooks.py로 한다. 이 도구는 그 전에 쓰는 빠른 확인이다.
- 작업 폴더는 임시 폴더다. 끝나면 지운다.
"""
import contextlib, importlib.util, io, os, shutil, sys, tempfile, traceback
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.CELLS


def run(code, ns):
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(code, "<cell>", "exec"), ns)
        return True, buf.getvalue()
    except BaseException:
        return False, traceback.format_exc(limit=2)


def solution(cells):
    ns, errs = {"__name__": "__main__"}, []
    for i, c in enumerate(cells):
        if c[0] == "run" or c[0] == "todo":
            ok, out = run(c[1] if c[0] == "run" else c[2], ns)
            if not ok:
                errs.append(f"해설 셀 {i}: {out}")
    return errs


def problem(cells):
    ns, errs, seen_todo, expect_fail = {"__name__": "__main__"}, [], False, False
    for i, c in enumerate(cells):
        if c[0] == "todo":
            run(c[1], ns)
            seen_todo, expect_fail = True, True
        elif c[0] == "run":
            ok, out = run(c[1], ns)
            if expect_fail:
                if ok:
                    errs.append(f"문제 셀 {i}: 빈칸 바로 뒤 점검이 통과했다(점검이 허술하다)")
                expect_fail = False
            elif not seen_todo and not ok:
                errs.append(f"문제 셀 {i}: 첫 빈칸 전 준비 셀이 실패했다\n{out}")
    if not seen_todo:
        errs.append("todo 셀이 없다")
    return errs


path = Path(sys.argv[1]).resolve()
cells = load(path)
kinds = {c[0] for c in cells}
bad = kinds - {"md", "run", "todo", "sol"}
work = tempfile.mkdtemp(prefix="steps_")
cwd = os.getcwd()
try:
    os.chdir(work)
    errs = ([f"알 수 없는 셀 종류 {sorted(bad)}"] if bad else []) + solution(cells) + problem(cells)
finally:
    os.chdir(cwd)
    shutil.rmtree(work, ignore_errors=True)
for e in errs:
    print("[실패]", e)
n_todo = sum(c[0] == "todo" for c in cells)
print(f"{path.name}: 셀 {len(cells)}개, 빈칸 {n_todo}개, 문제 {len(errs)}개")
sys.exit(1 if errs else 0)
