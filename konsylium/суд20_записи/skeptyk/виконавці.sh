#!/bin/sh
# виконавці.sh ПРОГРАМА [прапорці] — Атанор (ngr18) проти еталона: вивід, код, слід (без інтерпретатора, часу, хешів)
P=$1; shift
export NIGREDO_HOME=/home/claude/nigredo/konsylium/суд20_записи/skeptyk/home
T=$(mktemp -d)
/home/claude/nigredo/konsylium/суд20_записи/ngr18.sh $P --слід $T/a.слід "$@" > $T/a.out 2>&1; echo "код $?" >> $T/a.out
/home/claude/nigredo/konsylium/суд20_записи/нгр18_еталон.sh $P --слід $T/b.слід "$@" > $T/b.out 2>&1; echo "код $?" >> $T/b.out
norm() { [ -f "$1" ] && python3 -c '
import json,sys
for l in open(sys.argv[1]):
    d=json.loads(l)
    for k in ("час","запуск","хеш","попередній","інтерпретатор"): d.pop(k,None)
    print(json.dumps(d,ensure_ascii=False))' "$1"; }
I=$(head -1 $T/a.слід 2>/dev/null | python3 -c 'import json,sys;print(json.loads(sys.stdin.read()).get("інтерпретатор","?")[:12])' 2>/dev/null)
norm $T/a.слід > $T/a.n; norm $T/b.слід > $T/b.n
if cmp -s $T/a.out $T/b.out && cmp -s $T/a.n $T/b.n; then echo "ОДНАКОВО ($I): $(tail -1 $T/a.out); $(tail -1 $T/a.n | cut -c1-100)"
else echo "РІЗНЕ ($I)"; diff $T/a.out $T/b.out | head -20; diff $T/a.n $T/b.n | head -10; fi
rm -rf $T
