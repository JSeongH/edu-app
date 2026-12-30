#!/usr/bin/env bash
# cs 9장 lab 블록 재생성: strace로 write 시스템 콜 관찰.
# x86-64 Linux(Ubuntu 24.04), GCC 13.3, strace 6.8, Python 3.12에서 만든 출력이다.
# Docker는 쓰지 않는다. 임시 폴더에서 빌드하고 끝나면 지운다.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp "$here/hello.c" "$work/"
cd "$work"

echo "@@lab 1"
strace -V | head -n 1

echo "@@lab 2"
gcc -std=c17 -Wall -o hello hello.c
strace -o trace.txt -e trace=write ./hello
cat trace.txt

echo "@@lab 3"
strace -o trace_py.txt -e trace=write python3.12 -c 'import os; os.write(1, "안녕\n".encode())'
cat trace_py.txt
