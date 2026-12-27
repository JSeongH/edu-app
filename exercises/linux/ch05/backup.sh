#!/usr/bin/env bash
# backup.sh: 폴더를 tar.gz로 묶어 ~/linux-course/backups에 저장한다
# 사용법: ./backup.sh 폴더... | ./backup.sh -f 목록파일 | ./backup.sh list
set -euo pipefail

dest="$HOME/linux-course/backups"
stamp="$(date +%Y%m%d-%H%M%S)"
failed=0

log() {
  printf '[%s] %s\n' "$(date +%H:%M:%S)" "$*"
}

usage() {
  printf '사용법: %s 폴더... | -f 목록파일 | list\n' "$0" >&2
}

backup_one() {
  local src="$1" name
  if [[ ! -d "$src" ]]; then
    log "건너뜀: $src 폴더가 없다"
    return 1
  fi
  name="$(basename "$src")"
  tar -czf "$workdir/$name.tar.gz" -C "$(dirname "$src")" "$name" || return 1
  mv "$workdir/$name.tar.gz" "$dest/$name-$stamp.tar.gz" || return 1
  log "저장: $dest/$name-$stamp.tar.gz"
}

backup_all() {
  local src
  for src in "$@"; do
    backup_one "$src" || failed=$((failed + 1))
  done
}

backup_list() {
  local file="$1" src
  if [[ ! -f "$file" ]]; then
    usage
    exit 2
  fi
  while IFS= read -r src; do
    [[ -z "$src" || "$src" == \#* ]] && continue
    backup_one "$src" || failed=$((failed + 1))
  done < "$file"
}

if [[ $# -eq 0 ]]; then
  usage
  exit 2
fi
mkdir -p "$dest"
workdir="$(mktemp -d)"
trap 'rm -rf "$workdir"' EXIT

case "$1" in
  list)      ls -1 "$dest" ;;
  -h|--help) usage ;;
  -f)        backup_list "${2:-}" ;;
  *)         backup_all "$@" ;;
esac

if [[ $failed -gt 0 ]]; then
  log "실패 $failed개"
  exit 1
fi
