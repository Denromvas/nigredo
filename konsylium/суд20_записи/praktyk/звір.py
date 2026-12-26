#!/usr/bin/env python3
"""Звірка: програма(и) під кількома виконавцями. звір.py [-x A,E,17,AL] ПРОГ1 [ПРОГ2] [-- прапорці]
Якщо дві програми — порівнює їх між собою під кожним виконавцем (форма проти літерала)."""
import json, subprocess, sys, os
D = os.path.dirname(os.path.abspath(__file__))
EX = {'A': '../ngr18.sh', 'E': '../нгр18_еталон.sh', '17': '../ngr17.sh', 'AL': '../альбедо18.sh'}
SKIP = {'час', 'запуск', 'хеш', 'попередній', 'програма', 'sha256'}
args = sys.argv[1:]
exs = ['A', 'E']
if args and args[0] == '-x':
    exs = args[1].split(','); args = args[2:]
flags = []
if '--' in args:
    i = args.index('--'); flags = args[i+1:]; args = args[:i]
progs = args
def run(ex, prog):
    tr = os.path.join(D, 'сліди', f'{os.path.basename(prog)}.{ex}.jsonl')
    if os.path.exists(tr): os.remove(tr)
    import shutil; shutil.rmtree(tr + '.дані', ignore_errors=True)
    if os.path.exists(tr + '.дані'): os.remove(tr + '.дані')
    env = dict(os.environ)
    if ex == 'AL': env['NIGREDO_HOME'] = os.path.join(D, 'дім_альбедо')
    r = subprocess.run([EX[ex], '--слід', tr] + flags + [prog], cwd=D, capture_output=True, text=True, env=env, timeout=600)
    t = []
    interp = ''
    if os.path.exists(tr):
        for x in open(tr, encoding='utf-8'):
            if x.strip():
                d = json.loads(x)
                if d.get('подія') == 'початок': interp = d.get('інтерпретатор', '')
                t.append({k: v for k, v in d.items() if k not in SKIP and not (d.get('подія') == 'початок' and k == 'інтерпретатор')})
    return r, t, interp
res = {}
for p in progs:
    for ex in exs:
        res[(p, ex)] = run(ex, p)
        r, t, i = res[(p, ex)]
        print(f'== {p} [{ex}] код {r.returncode} інтерпретатор {i[:20]} записів сліду {len(t)}')
        print('  stdout:', repr(r.stdout[-400:]))
        if r.stderr.strip(): print('  stderr:', repr(r.stderr[-400:]))
def cmp(a, b, la, lb):
    ra, ta, _ = a; rb, tb, _ = b
    same = ra.stdout == rb.stdout and ra.returncode == rb.returncode and ta == tb
    print(f'-- {la} vs {lb}: {"ОДНАКОВО" if same else "РІЗНИТЬСЯ"}')
    if not same:
        if ra.stdout != rb.stdout: print('   stdout різний')
        if ra.returncode != rb.returncode: print('   код', ra.returncode, rb.returncode)
        if ra.stderr != rb.stderr: print('   stderr:', repr(ra.stderr[-300:]), '|', repr(rb.stderr[-300:]))
        for k, (x, y) in enumerate(zip(ta, tb)):
            if x != y: print('   слід №', k+1, json.dumps(x, ensure_ascii=False)[:400], '\n        ', json.dumps(y, ensure_ascii=False)[:400]); break
        if len(ta) != len(tb): print('   довжина сліду', len(ta), len(tb))
for p in progs:
    for e1, e2 in zip(exs, exs[1:]):
        cmp(res[(p, e1)], res[(p, e2)], f'{p}[{e1}]', f'{p}[{e2}]')
if len(progs) == 2:
    for ex in exs:
        cmp(res[(progs[0], ex)], res[(progs[1], ex)], f'{progs[0]}[{ex}]', f'{progs[1]}[{ex}]')
