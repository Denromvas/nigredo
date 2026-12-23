#!/bin/sh
# run.sh ПРОГРАМА [прапорці] — еталон (заморожена3) і Атанор
D=/home/claude/суд19/суд/novachok
export NIGREDO_HOME=$D/home TMPDIR=$D/tmp PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$1")"
f=$(basename "$1"); shift
echo "--- еталон"; timeout 300 python3 -B /home/claude/суд19/заморожена3/interpreter/ngr.py "$f" "$@"; echo "[код $?]"
echo "--- атанор"; timeout 300 /home/claude/суд19/athanor19 "$f" "$@"; echo "[код $?]"
