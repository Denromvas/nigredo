import json, sys, subprocess, os
# порівняти.py A.ngr B.ngr [прапорці...] — вивід, код і слід (без часу, запуску, хешу, програми, sha256) двох програм на двох виконавцях
D = os.path.dirname(os.path.abspath(__file__))
SKIP = ('час', 'запуск', 'хеш', 'попередній', 'програма', 'sha256')
def run(tool, prog, flags):
    tr = os.path.join(D, 'сліди', os.path.basename(prog) + '.' + tool + '.jsonl')
    import shutil
    for z in (tr, tr + '.дані'):
        if os.path.isdir(z): shutil.rmtree(z)
        elif os.path.exists(z): os.remove(z)
    r = subprocess.run([os.path.join(D, '..', tool + '.sh'), '--слід', tr] + flags + [prog], capture_output=True, text=True, timeout=600)
    recs = []
    if os.path.exists(tr):
        for x in open(tr, encoding='utf-8'):
            if x.strip():
                d = json.loads(x); recs.append({k: v for k, v in d.items() if k not in SKIP})
    return r.returncode, r.stdout, r.stderr, recs
a, b, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
res = {}
for t in ('ngr18', 'нгр18_еталон'):
    for p in (a, b):
        res[(t, p)] = run(t, p, flags)
for t in ('ngr18', 'нгр18_еталон'):
    ra, rb = res[(t, a)], res[(t, b)]
    interp = ra[3][0].get('інтерпретатор') if ra[3] else None
    same = ra[0] == rb[0] and ra[1] == rb[1] and ra[3] == rb[3]
    print(f'{t}: код {ra[0]}/{rb[0]} вивід {"=" if ra[1]==rb[1] else "≠"} слід {"=" if ra[3]==rb[3] else "≠"} ({len(ra[3])} записів) інтерпретатор={interp}')
    if not same:
        for x, y in zip(ra[3], rb[3]):
            if x != y: print('  ≠', json.dumps(x, ensure_ascii=False)[:400], '\n   ', json.dumps(y, ensure_ascii=False)[:400]); break
        if ra[1] != rb[1]: print('  вивід A:', ra[1][-300:], '\n  вивід B:', rb[1][-300:])
        if ra[2] or rb[2]: print('  stderr A:', ra[2][-300:], '\n  stderr B:', rb[2][-300:])
# між виконавцями
x, y = res[('ngr18', a)], res[('нгр18_еталон', a)]
strip = lambda recs: [{k: v for k, v in r.items() if k != 'інтерпретатор'} for r in recs]
print(f'Атанор↔еталон (A): код {x[0]}/{y[0]} вивід {"=" if x[1]==y[1] else "≠"} слід {"=" if strip(x[3])==strip(y[3]) else "≠"} stderr {"=" if x[2]==y[2] else "≠"}')
if x[2] != y[2]: print('  A stderr Атанор:', x[2][-300:], '\n  A stderr еталон:', y[2][-300:])
if strip(x[3]) != strip(y[3]):
    for p, q in zip(strip(x[3]), strip(y[3])):
        if p != q: print('  ≠', json.dumps(p, ensure_ascii=False)[:400], '\n   ', json.dumps(q, ensure_ascii=False)[:400]); break
print('stdout A:', res[('нгр18_еталон', a)][1][:300].replace('\n', ' | '))
if res[('нгр18_еталон', a)][2]: print('stderr A:', res[('нгр18_еталон', a)][2][-300:])
