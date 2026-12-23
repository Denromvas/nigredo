#!/bin/sh
# sweep.sh ВИРАЗ  — для --розмір N: чи працює 【ξ X】 і 【☂ X λe e】
X="$1"; shift
for n in "$@"; do
  a=$(./run.sh 3 -e "🜂
» 【ξ $X】" --розмір $n 2>&1 | head -c 90 | tr '\n' ' ')
  b=$(./run.sh 3 -e "🜂
» 【☂ $X λe e】" --розмір $n 2>&1 | head -c 60 | tr '\n' ' ')
  echo "$n | ξ: $a | ☂: $b"
done
