#!/bin/bash
# $1 = відносний шлях програми; запуск з теки копія
f="$1"; k=$(echo "$f" | tr '/' '_')
d=$(dirname "$f"); b=$(basename "$f")
cd "/home/claude/суд19/суд/movoznavets/копія/$d" || exit
for v in E O; do
  if [ $v = E ]; then R=/home/claude/суд19/суд/нгр17_еталон.sh; else R=/home/claude/суд19/суд/ngr16.sh; fi
  timeout 60 $R "$b" </dev/null >/home/claude/суд19/суд/movoznavets/сум2/$k.$v.out 2>/home/claude/суд19/суд/movoznavets/сум2/$k.$v.err
  echo $? > /home/claude/суд19/суд/movoznavets/сум2/$k.$v.code
done
