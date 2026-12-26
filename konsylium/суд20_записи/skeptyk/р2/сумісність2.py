#!/usr/bin/env python3
"""ngr17 проти чернетки 1.8 (еталон і Атанор): вивід, код, слід (без часу/запуску/хешів/версії/інтерпретатора)."""
import json, os, random, subprocess, sys, tempfile, concurrent.futures as cf
R = '/home/claude/суд20/заморожена'
J = '/home/claude/nigredo/konsylium/суд20_записи'
EX = {'17': J + '/ngr17.sh', '18е': J + '/нгр18_еталон.sh', '18а': J + '/ngr18.sh'}
env = dict(os.environ, NIGREDO_HOME=J + '/skeptyk/дім2')
def norm(p):
    out = []
    try:
        for l in open(p):
            d = json.loads(l)
            for k in ('час', 'запуск', 'хеш', 'попередній', 'версія', 'інтерпретатор'): d.pop(k, None)
            out.append(d)
    except FileNotFoundError:
        return None
    return out
def run(x, prog, td):
    tr = os.path.join(td, x + '.слід')
    try:
        r = subprocess.run([EX[x], prog, '--слід', tr, '--кроки', '2000000'], cwd=os.path.dirname(prog), env=env,
                           capture_output=True, timeout=60)
        o = (r.returncode, r.stdout.decode('utf-8', 'replace').replace(J + '/ngr17.sh', ''), r.stderr.decode('utf-8', 'replace'))
    except subprocess.TimeoutExpired:
        return ('час',)
    return o + (json.dumps(norm(tr), ensure_ascii=False, sort_keys=True),)
def one(prog):
    with tempfile.TemporaryDirectory() as td:
        a = run('17', prog, td); b = run('18е', prog, td); c = run('18а', prog, td)
    res = []
    if a != b: res.append('17≠18е')
    if b != c: res.append('18е≠18а')
    return prog, res, a, b, c
progs = [l.strip() for l in open(sys.argv[1])]
bad = 0
with cf.ThreadPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 6) as ex:
    for prog, res, a, b, c in ex.map(one, progs):
        if res:
            bad += 1
            print('✗', prog, res)
            for nm, (u, v) in (('17/18е', (a, b)), ('18е/18а', (b, c))):
                if u != v and len(u) > 1 and len(v) > 1:
                    for i, lab in enumerate(('код', 'stdout', 'stderr', 'слід')):
                        if u[i] != v[i]:
                            print('  ', nm, lab, repr(u[i])[:300], '|', repr(v[i])[:300])
                elif u != v:
                    print('  ', nm, u[:1], v[:1])
print(f'програм {len(progs)}, розбіжностей {bad}')
