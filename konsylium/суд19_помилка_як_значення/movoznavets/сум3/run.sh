#!/bin/sh
# звірка 1.6 (O) проти заморожена4 (E) на копії examples/tests
. /home/claude/суд19/суд/movoznavets/env.sh
cd /home/claude/суд19/суд/movoznavets/копія
out=/home/claude/суд19/суд/movoznavets/сум3
n=0; d=0
while read f; do
  k=$(echo "$f" | sed 's|^\./||; s|/|_|g')
  for w in O E; do
    eval x=\$$w
    timeout 60 $x "$f" </dev/null >"$out/$k.$w.out" 2>"$out/$k.$w.err"; echo $? >"$out/$k.$w.code"
  done
  n=$((n+1))
  if ! cmp -s "$out/$k.O.out" "$out/$k.E.out" || ! cmp -s "$out/$k.O.err" "$out/$k.E.err" || ! cmp -s "$out/$k.O.code" "$out/$k.E.code"; then d=$((d+1)); echo "РІЗНЕ $f"; fi
done < /home/claude/суд19/суд/movoznavets/список.txt
echo "програм $n, різних $d"
