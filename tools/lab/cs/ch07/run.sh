#!/usr/bin/env bash
# cs 7장 lab 블록 재생성: gcc -S 어셈블리와 objdump 기계어.
# x86-64 Linux, GCC 13.3(Ubuntu 24.04)에서 만든 출력이다. 다른 컴파일러·버전·CPU에서는 달라진다.
# Docker는 쓰지 않는다. 임시 폴더에서 빌드하고 끝나면 지운다.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp "$here/frame.c" "$here/fact.c" "$work/"
cd "$work"

echo "@@lab 1"
gcc --version | head -n 1

echo "@@lab 2"
gcc -std=c17 -O0 -S -fno-asynchronous-unwind-tables frame.c
sed -n '/^add3:/,/\.size/p' frame.s

echo "@@lab 3"
sed -n '/^main:/,/\.size/p' frame.s

echo "@@lab 4"
gcc -std=c17 -O0 -c frame.c
objdump -d frame.o | sed -n '/<add3>:/,/^$/p'

echo "@@lab 5"
gcc -std=c17 -O0 -S -fno-asynchronous-unwind-tables fact.c
sed -n '/^fact:/,/\.size/p' fact.s

echo "@@lab 6"
gcc -std=c17 -O2 -S -fno-asynchronous-unwind-tables -o fact_O2.s fact.c
sed -n '/^fact:/,/\.size/p' fact_O2.s
sed -n '/^main:/,/\.size/p' fact_O2.s
