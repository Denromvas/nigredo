#!/bin/sh
# run.sh ПРОГРАМА [прапорці] — до (заморожена3), після (заморожена4), Атанор
D=/home/claude/суд19/суд/novachok
export NIGREDO_HOME=$D/home TMPDIR=$D/tmp PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$1")"; f=$(basename "$1"); shift
echo "--- до (з3)"; timeout 300 python3 -B /home/claude/суд19/заморожена3/interpreter/ngr.py "$f" "$@"; echo "[код $?]"
echo "--- після (з4)"; timeout 300 python3 -B /home/claude/суд19/заморожена4/interpreter/ngr.py "$f" "$@"; echo "[код $?]"
echo "--- атанор"; timeout 300 /home/claude/суд19/athanor19 "$f" "$@"; echo "[код $?]"
