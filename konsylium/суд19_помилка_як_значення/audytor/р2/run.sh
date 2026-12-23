#!/bin/sh
# run.sh ПРОБА [прапорці] — до (заморожена, раунд 1), після (заморожена2), Атанор
export NIGREDO_HOME=/home/claude/суд19/суд/audytor/нгхом
f=$1; shift
for v in до після атанор; do
  case $v in
    до) cmd="python3 -B /home/claude/суд19/заморожена/interpreter/ngr.py";;
    після) cmd="python3 -B /home/claude/суд19/заморожена2/interpreter/ngr.py";;
    атанор) cmd="/home/claude/суд19/athanor19";;
  esac
  echo "--- $v"
  ( timeout 600 $cmd "$f" "$@" 2>&1 ); echo "[код $?]"
done
