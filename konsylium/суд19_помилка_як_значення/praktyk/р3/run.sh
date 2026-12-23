#!/bin/sh
# run.sh ВЕРСІЯ ПРОГРАМА [прапорці]  ВЕРСІЯ: 3 (раунд2б), 5 (раунд3б), 16, А (Атанор)
export NIGREDO_HOME=/home/claude/суд19/суд/praktyk/home TMPDIR=/home/claude/суд19/суд/praktyk/tmp
v=$1; shift
case $v in
 3) exec python3 -B /home/claude/суд19/заморожена3/interpreter/ngr.py "$@";;
 5) exec python3 -B /home/claude/суд19/заморожена5/interpreter/ngr.py "$@";;
 16) exec python3 -B /home/claude/суд19/норма16/interpreter/ngr.py "$@";;
 А) exec /home/claude/суд19/athanor19 "$@";;
esac
