#!/usr/bin/env bash
# netsec 12장 실험 재실행 스크립트. 원고의 lab 블록 순서대로 @@lab k를 찍는다.
# data/report.txt와 data/todo.txt는 원고 12-5절의 printf 두 줄로 만든 것과 같다.
set -euo pipefail
cd "$(dirname "$0")"
C="docker compose -p ns12 -f compose.yaml"
trap '$C down -v >/dev/null 2>&1' EXIT
$C up -d >/dev/null 2>&1
for h in vuln safe; do
  for i in $(seq 1 20); do $C exec -T $h sh -c 'ss -tln | grep -q ":8080 "' 2>/dev/null && break; sleep 1; done
done

echo "@@lab 1"
$C exec -T client curl -s "http://10.77.12.2:8080/memos?owner=alice"

echo "@@lab 2"
$C exec -T client curl -s --get --data-urlencode "owner=alice' OR '1'='1" http://10.77.12.2:8080/memos
$C exec -T client curl -s --get --data-urlencode "owner=alice' OR '1'='1" http://10.77.12.3:8080/memos

echo "@@lab 3"
$C exec -T client curl -s -w '%{http_code}\n' --get --data-urlencode "owner=alice'" http://10.77.12.2:8080/memos
$C exec -T client curl -s -w '%{http_code}\n' --get --data-urlencode "owner=alice'" http://10.77.12.3:8080/memos

echo "@@lab 4"
$C exec -T client curl -s "http://10.77.12.2:8080/lines?name=report.txt"
$C exec -T client curl -s --get --data-urlencode "name=report.txt; id" http://10.77.12.2:8080/lines
$C exec -T client curl -s -w '%{http_code}\n' --get --data-urlencode "name=report.txt; id" http://10.77.12.3:8080/lines

echo "@@lab 5"
$C exec -T client sh -c "wc -l report.txt; id"
$C exec -T client wc -l "report.txt; id" 2>&1 || true

echo "@@lab 6"
$C exec -T client curl -s --get --data-urlencode "q=<script>alert(1)</script>" http://10.77.12.2:8080/search
$C exec -T client curl -s --get --data-urlencode "q=<script>alert(1)</script>" http://10.77.12.3:8080/search

echo "@@lab 7"
$C exec -T client curl -s --data-urlencode "text=좋은 글<script>alert(2)</script>" http://10.77.12.2:8080/comment
$C exec -T client curl -s http://10.77.12.2:8080/board
$C exec -T client curl -s --data-urlencode "text=좋은 글<script>alert(2)</script>" http://10.77.12.3:8080/comment
$C exec -T client curl -s http://10.77.12.3:8080/board

echo "@@lab 8"
$C logs --no-log-prefix vuln | sed -E 's/ - - \[[^]]*\]//'

echo "@@lab 9"
$C logs --no-log-prefix safe | grep 거부 | sed -E 's/ - - \[[^]]*\]//'
