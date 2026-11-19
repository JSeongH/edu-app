"""Compile and run trusted C17 examples from this repository."""

import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def run_c(source):
    """Return (exit status, stdout, stderr lines, verification failure)."""
    compiler = os.environ.get("EDU_C_COMPILER") or shutil.which("gcc") or shutil.which("clang")
    if not compiler:
        return None, "", [], "PATH에 gcc 또는 clang이 없다. EDU_C_COMPILER로 실행 파일을 지정할 수 있다."
    driver = [compiler, "cc"] if Path(compiler).stem.lower() == "zig" else [compiler]
    options = {"capture_output": True, "encoding": "utf-8", "errors": "replace", "stdin": subprocess.DEVNULL}
    with TemporaryDirectory(prefix="edu-c-") as folder:
        work = Path(folder)
        (work / "example.c").write_text(source, encoding="utf-8", newline="\n")
        executable = work / ("example.exe" if os.name == "nt" else "example")
        try:
            build = subprocess.run(
                [*driver, "-std=c17", "-Wall", "-Wextra", "-Werror", "-pedantic", "example.c", "-o", executable.name],
                cwd=work, timeout=120, **options,
            )
            if build.returncode != 0:
                return None, "", [], f"컴파일 실패\n{build.stderr.strip()}"
            run = subprocess.run([str(executable)], cwd=work, timeout=10, **options)
        except subprocess.TimeoutExpired as exc:
            return None, "", [], f"{exc.timeout}초 시간 제한 초과"
        except OSError as exc:
            return None, "", [], str(exc)
    return run.returncode, run.stdout, run.stderr.splitlines(), None


FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


def code_blocks(text):
    marker = None
    for number, line in enumerate(text.splitlines(), 1):
        match = FENCE.match(line)
        if marker is None:
            if match:
                marker, tag = match.group(1), match.group(2).strip()
                start, lines = number, []
        elif match and match.group(1).startswith(marker) and not match.group(2).strip():
            yield start, tag, "\n".join(lines) + ("\n" if lines else "")
            marker = None
        else:
            lines.append(line)
    if marker is not None:
        raise ValueError(f"{start}행의 코드 블록을 닫지 않았다")


def check(path):
    blocks = list(code_blocks(path.read_text(encoding="utf-8")))
    failures = []
    count = 0
    for index, (line, tag, source) in enumerate(blocks):
        if tag == "output" and (index == 0 or blocks[index - 1][1] != "c"):
            failures.append(f"{line}행: 바로 앞에 C 코드 블록이 없다")
        if tag != "c":
            continue
        count += 1
        if index + 1 == len(blocks) or blocks[index + 1][1] != "output":
            failures.append(f"{line}행: C 코드 블록 뒤에 출력 블록이 없다")
            continue
        expected = blocks[index + 1][2]
        status, output, errors, failure = run_c(source)
        if failure or status != 0 or errors:
            failures.append(f"{line}행: {failure or f'실행 종료 {status}: {errors}'}")
        elif output != expected:
            failures.append(f"{line}행: 실제 출력 {output!r} ≠ 기대 출력 {expected!r}")
    if not count:
        failures.append("실행할 C 코드 블록이 없다")
    for message in failures:
        print(f"[{path.name}] {message}")
    print(f"[{path.name}] C 코드 {count}개, 실패 {len(failures)}건")
    return not failures


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2:
        sys.exit("Usage: check_c_snippets.py CHAPTER.md")
    try:
        sys.exit(0 if check(Path(sys.argv[1])) else 1)
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
