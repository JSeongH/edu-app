"""Syntax-check repository Bash examples without executing their commands.

Predict questions use run_bash_predict(), which accepts only literal printf
commands and runs them in a temporary directory.
"""

import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


FENCE = re.compile(r"^ {0,3}((?:\x60){3,}|~{3,})(.*)$")
PRINTF_LINE = re.compile(r"^\s*printf(?P<args>(?:\s+'[^'\n]*')+)\s*$")


def find_bash():
    configured = os.environ.get("EDU_BASH")
    if configured:
        candidate = shutil.which(configured) or configured
        if Path(candidate).is_file():
            return str(Path(candidate).resolve())
        return None
    found = shutil.which("bash") or shutil.which("bash.exe")
    if found:
        return found
    if os.name == "nt":
        for candidate in (
            Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Git/bin/bash.exe",
            Path("C:/Program Files/Git/bin/bash.exe"),
        ):
            if candidate.is_file():
                return str(candidate)
    return None


def code_blocks(text):
    marker = None
    for number, line in enumerate(text.splitlines(), 1):
        match = FENCE.match(line)
        if marker is None:
            if match:
                marker = match.group(1)
                tag = match.group(2).strip()
                start, lines = number, []
        elif match and match.group(1).startswith(marker) and not match.group(2).strip():
            yield start, tag, "\n".join(lines) + ("\n" if lines else "")
            marker = None
        else:
            lines.append(line)
    if marker is not None:
        raise ValueError(f"{start}행의 코드 블록을 닫지 않았다")


def syntax_check(source, bash):
    with TemporaryDirectory(prefix="edu-bash-") as folder:
        work = Path(folder)
        env = {"PATH": os.environ.get("PATH", ""), "LC_ALL": "C", "LANG": "C"}
        try:
            result = subprocess.run(
                [bash, "--noprofile", "--norc", "-n"],
                cwd=work,
                env=env,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                input=source,
                timeout=10,
            )
        except subprocess.TimeoutExpired:
            return "10초 시간 제한 초과"
        except OSError as exc:
            return str(exc)
    if result.returncode:
        return result.stderr.strip() or f"종료 코드 {result.returncode}"
    return None


def run_bash_predict(source):
    """Run only literal printf lines; return C-checker-compatible result fields."""
    bash = find_bash()
    if not bash:
        return None, "", [], "Bash를 찾지 못했다. EDU_BASH로 실행 파일을 지정할 수 있다."
    lines = [line for line in source.splitlines() if line.strip()]
    if len(lines) != 1:
        return None, "", ["printf 예측은 한 줄 명령 하나만 허용한다."], "안전한 printf 문항이 아니다."
    arguments = []
    for line in lines:
        match = PRINTF_LINE.fullmatch(line)
        if not match:
            return None, "", ["허용된 명령은 작은따옴표 인수만 사용하는 printf뿐이다."], "안전한 printf 문항이 아니다."
        tail = match.group("args")
        line_arguments = []
        position = 0
        while position < len(tail):
            while position < len(tail) and tail[position].isspace():
                position += 1
            if position == len(tail) or tail[position] != "'":
                return None, "", [], "안전한 printf 문항이 아니다."
            end = tail.find("'", position + 1)
            if end < 0:
                return None, "", [], "안전한 printf 문항이 아니다."
            line_arguments.append(tail[position + 1:end])
            position = end + 1
        if not line_arguments:
            return None, "", [], "안전한 printf 문항이 아니다."
        arguments.extend(line_arguments)
    with TemporaryDirectory(prefix="edu-bash-predict-") as folder:
        env = {"PATH": os.environ.get("PATH", ""), "LC_ALL": "C", "LANG": "C"}
        try:
            result = subprocess.run(
                [bash, "--noprofile", "--norc", "-e", "-u", "-o", "pipefail", "-c", 'printf "$@"', "edu-bash-predict", *arguments],
                cwd=folder,
                env=env,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                stdin=subprocess.DEVNULL,
                timeout=5,
            )
        except subprocess.TimeoutExpired:
            return None, "", [], "5초 시간 제한 초과"
        except OSError as exc:
            return None, "", [], str(exc)
    return result.returncode, result.stdout, result.stderr.splitlines(), None


def check(path, allow_none=False):
    blocks = list(code_blocks(path.read_text(encoding="utf-8")))
    failures = []
    bash_blocks = [(line, body) for line, tag, body in blocks if tag == "bash"]
    bash = find_bash()
    if not bash:
        failures.append("Bash를 찾지 못했다. EDU_BASH로 실행 파일을 지정할 수 있다.")
    elif not bash_blocks and not allow_none:
        failures.append("문법 검사할 bash 코드 블록이 없다")
    else:
        for line, source in bash_blocks:
            failure = syntax_check(source, bash)
            if failure:
                failures.append(f"{line}행: Bash 문법 검사 실패\n{failure}")
    for message in failures:
        print(f"[{path.name}] {message}")
    print(f"[{path.name}] Bash 코드 {len(bash_blocks)}개, 실행 없이 문법 검사, 실패 {len(failures)}건")
    return not failures


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    # --allow-none: 셸 명령이 없는 장도 통과시킨다(claude 과목)
    args = [a for a in sys.argv[1:] if a != "--allow-none"]
    if len(args) != 1:
        sys.exit("Usage: check_bash_snippets.py [--allow-none] CHAPTER.md")
    try:
        sys.exit(0 if check(Path(args[0]), "--allow-none" in sys.argv) else 1)
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
