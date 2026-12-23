#!/bin/bash
# р.sh ВИКОНАВЕЦЬ ВЛАСНИК файл [аргументи] — запуск із кодом
w=$1; o=$2; shift 2
NIGREDO_HOME=/home/claude/суд18/суд/praktyk/$o /home/claude/суд18/суд/$w.sh "$@" 2>&1
echo "[код $?]"
