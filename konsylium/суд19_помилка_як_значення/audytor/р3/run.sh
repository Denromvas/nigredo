#!/bin/sh
# run.sh ПРОБА [прапорці] — 1.6, до (заморожена2, мій раунд 2), після (заморожена5), Атанор
export NIGREDO_HOME=/home/claude/суд19/суд/audytor/нгхом
f=$1; shift
for v in 1.6 до після атанор; do
  case $v in
    1.6) cmd="python3 -B /home/claude/суд19/норма16/interpreter/ngr.py";;
    до) cmd="python3 -B /home/claude/суд19/заморожена2/interpreter/ngr.py";;
    після) cmd="python3 -B /home/claude/суд19/заморожена5/interpreter/ngr.py";;
    атанор) cmd="/home/claude/суд19/athanor19";;
  esac
  echo "--- $v"
  ( timeout 600 $cmd "$f" "$@" 2>&1 ); echo "[код $?]"
done
