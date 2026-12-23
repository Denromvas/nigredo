#!/bin/bash
# найменше --кроки, з яким програма $1 доходить до кінця (код 0)
E=${E:-/home/claude/суд19/суд/нгр17_еталон.sh}
lo=1; hi=${2:-200000}
while [ $lo -lt $hi ]; do mid=$(( (lo+hi)/2 )); if $E "$1" --кроки $mid >/dev/null 2>&1; then hi=$mid; else lo=$((mid+1)); fi; done
echo $lo
