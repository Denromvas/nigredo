#!/bin/sh
# порівняти.sh ВИКОНАВЕЦЬ A.ngr B.ngr [прапорці] — вивід, код і слід (без часу, запуску, хешів, назви програми)
X=$1; A=$2; B=$3; shift 3
export NIGREDO_HOME=/home/claude/nigredo/konsylium/суд20_записи/skeptyk/home
T=$(mktemp -d)
$X $A --слід $T/a.слід "$@" > $T/a.out 2>&1; echo "код $?" >> $T/a.out
$X $B --слід $T/b.слід "$@" > $T/b.out 2>&1; echo "код $?" >> $T/b.out
norm() { [ -f "$1" ] && python3 -c '
import json,sys
for l in open(sys.argv[1]):
    d=json.loads(l)
    for k in ("час","запуск","хеш","попередній","sha256","програма"): d.pop(k,None)
    print(json.dumps(d,ensure_ascii=False))' "$1"; }
norm $T/a.слід > $T/a.n; norm $T/b.слід > $T/b.n
if cmp -s $T/a.out $T/b.out && cmp -s $T/a.n $T/b.n; then echo "ОДНАКОВО: $(tail -1 $T/a.out); інтерпретатор $(head -1 $T/a.n | python3 -c 'import json,sys;print(json.loads(sys.stdin.read()).get("інтерпретатор","?")[:12])' 2>/dev/null); $(tail -1 $T/a.n | cut -c1-120)"
else echo "РІЗНЕ"; diff $T/a.out $T/b.out | head -20; diff $T/a.n $T/b.n | head -20; fi
rm -rf $T
