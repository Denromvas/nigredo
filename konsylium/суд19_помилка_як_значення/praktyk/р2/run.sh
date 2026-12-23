#!/bin/sh
# run.sh ВЕРСІЯ ПРОГРАМА [прапорці]  ВЕРСІЯ: 1 (раунд1), 3 (раунд2б), 16, А (Атанор)
export NIGREDO_HOME=/home/claude/суд19/суд/praktyk/home
v=$1; shift
case $v in
 1) exec python3 -B /home/claude/суд19/заморожена/interpreter/ngr.py "$@";;
 3) exec python3 -B /home/claude/суд19/заморожена3/interpreter/ngr.py "$@";;
 16) exec python3 -B /home/claude/суд19/норма16/interpreter/ngr.py "$@";;
 А) exec /home/claude/суд19/athanor19 "$@";;
esac
