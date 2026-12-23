#!/bin/sh
# r1.sh ПРОГРАМА [прапорці] — еталон раунду 1 (заморожена)
D=/home/claude/суд19/суд/novachok
export NIGREDO_HOME=$D/home TMPDIR=$D/tmp PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$1")"; f=$(basename "$1"); shift
timeout 300 python3 -B /home/claude/суд19/заморожена/interpreter/ngr.py "$f" "$@"; echo "[код $?]"
