#!/bin/sh
# р3.sh ПРОБА.ngr [прапорці] — 1.6, до (заморожена2 8d16246), після (заморожена5 dafd57b), Атанор
O=/home/claude/суд19/суд/orkestrator
export NIGREDO_HOME=$O/home3 TMPDIR=$O/tmp PYTHONDONTWRITEBYTECODE=1
f=$1; shift
for w in 1.6 до після атанор; do
  case $w in
    1.6) cmd="/home/claude/суд19/суд/ngr16.sh";;
    до) cmd="python3 -B /home/claude/суд19/заморожена2/interpreter/ngr.py";;
    після) cmd="python3 -B /home/claude/суд19/заморожена5/interpreter/ngr.py";;
    атанор) cmd="/home/claude/суд19/athanor19";;
  esac
  echo "--- $w"
  if [ $w = атанор ]; then ( timeout 600 $cmd "$f" "$@" ) 2>&1; else ( ulimit -v 2000000; timeout 600 $cmd "$f" "$@" ) 2>&1; fi; echo "[код $?]"
done
