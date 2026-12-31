#!/usr/bin/env bash
# cs 10장 lab 블록 재실행(작성 환경 전용, Docker 불필요). tools/check_lab.py가 부른다.
# 학습자 환경처럼 PYTHONUNBUFFERED를 지우고 실행한다(설정돼 있으면 4번 블록 결과가 달라진다).
set -euo pipefail
cd "$(dirname "$0")"
unset PYTHONUNBUFFERED
PY=python3.12

echo "@@lab 1"
$PY fork_demo.py
echo "@@lab 2"
$PY buffer_demo.py | cat
echo "@@lab 3"
$PY -u buffer_demo.py | cat
echo "@@lab 4"
$PY zombie_demo.py
echo "@@lab 5"
$PY exec_demo.py
