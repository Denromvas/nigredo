#!/bin/bash
# сумісність: 1.6 / Атанор / еталон 1.7 (заморожена4) на копіях програм; вивід+код+кроки
export NIGREDO_HOME=/home/claude/суд19/суд/skeptyk/дім PYTHONDONTWRITEBYTECODE=1
S=/home/claude/суд19/суд; D=/home/claude/суд19/суд/skeptyk/сум3
n=0; dO=0; dA=0
while IFS= read -r f; do
  n=$((n+1)); cd "$(dirname "$f")"; b=$(basename "$f")
  o=$(timeout 60 $S/ngr16.sh "$b" </dev/null 2>&1; echo "код $?")
  a=$(timeout 60 $S/ngr17.sh "$b" </dev/null 2>&1; echo "код $?")
  e=$(timeout 60 $S/нгр17_еталон.sh "$b" </dev/null 2>&1; echo "код $?")
  o=$(echo "$o" | sed 's#/[^ ]*сліди/[^ ]*##g'); a=$(echo "$a" | sed 's#/[^ ]*сліди/[^ ]*##g'); e=$(echo "$e" | sed 's#/[^ ]*сліди/[^ ]*##g')
  [ "$o" != "$e" ] && { dO=$((dO+1)); echo "1.6≠ет: $f"; }
  [ "$a" != "$e" ] && { dA=$((dA+1)); echo "Ат≠ет: $f"; }
done < <(find $D -name '*.ngr' | sort)
echo "програм $n; 1.6≠еталон $dO; Атанор≠еталон $dA"
