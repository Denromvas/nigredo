#!/bin/bash
# найменше значення прапорця, з яким програма завершується з кодом 0 (бісекція)
t=$1; f=$2; fl=$3; lo=1; hi=${4:-100000}
while [ $lo -lt $hi ]; do m=$(( (lo+hi)/2 )); if $t $f $fl $m >/dev/null 2>&1; then hi=$m; else lo=$((m+1)); fi; done; echo $lo
