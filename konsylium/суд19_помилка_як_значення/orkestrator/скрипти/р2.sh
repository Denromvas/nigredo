#!/bin/sh
# р2.sh ПРОБА.ngr [прапорці] — до (заморожена 67d0374), після (заморожена2 8d16246), Атанор
O=/home/claude/суд19/суд/orkestrator
export NIGREDO_HOME=$O/home2 TMPDIR=$O/tmp PYTHONDONTWRITEBYTECODE=1
f=$1; shift
for w in до після атанор; do
  case $w in
    до) cmd="python3 -B /home/claude/суд19/заморожена/interpreter/ngr.py";;
    після) cmd="python3 -B /home/claude/суд19/заморожена2/interpreter/ngr.py";;
    атанор) cmd="/home/claude/суд19/athanor19";;
  esac
  echo "--- $w"
  if [ $w = атанор ]; then ( timeout 600 $cmd "$f" "$@" ) 2>&1; else ( ulimit -v 2000000; timeout 600 $cmd "$f" "$@" ) 2>&1; fi; echo "[код $?]"
done
