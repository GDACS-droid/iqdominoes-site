#!/bin/sh
# Replace the PT_TOKEN placeholder with the Apple provider token (digits only)
# in every tracked text file. Usage: scripts/set-apple-provider-token.sh <number>
set -eu
case "${1:-}" in
  ''|*[!0-9]*) echo "usage: $0 <digits-only provider token>" >&2; exit 2 ;;
esac
[ "$#" -eq 1 ] || { echo "usage: $0 <digits-only provider token>" >&2; exit 2; }
cd "$(dirname "$0")/.."
files=$(git grep -lI PT_TOKEN -- . ':!scripts/set-apple-provider-token.sh' ':!tests' || true)
if [ -z "$files" ]; then
  echo "No PT_TOKEN placeholder left; nothing changed." >&2
  exit 1
fi
count=0
for f in $files; do
  n=$(grep -o PT_TOKEN "$f" | wc -l)
  sed -i "s/PT_TOKEN/$1/g" "$f"
  count=$((count + n))
done
echo "Replaced $count occurrence(s) of PT_TOKEN in $(echo "$files" | wc -l) file(s)."
