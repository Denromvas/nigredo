#!/usr/bin/env python3
"""звір2.py [ПРОГ…] — раунд 2: Атанор і еталон нової копії (заморожена2) проти еталона раунду 1 (заморожена);
порівнює код, stdout, stderr, слід (без часу/хешу/запуску/інтерпретатора/версії)."""
import json, os, subprocess, sys, tempfile, glob
D = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.join(D, 'дім2'); os.makedirs(HOME, exist_ok=True)
SL = os.path.join(D, 'сл2'); os.makedirs(SL, exist_ok=True)
RUNS = [('ат2', [os.path.join(D, '../ngr18.sh')]), ('ет2', [os.path.join(D, '../нгр18_еталон.sh')]),
        ('ет1', ['python3', '/home/claude/суд20/заморожена/interpreter/ngr.py'])]
SKIP = {'час', 'запуск', 'хеш', 'попередній', 'інтерпретатор', 'sha256', 'версія'}
def run(cmd, prog, extra):
    tf = tempfile.mktemp(dir=SL)
    p = subprocess.run(cmd + [os.path.basename(prog)] + extra + ['--слід', tf], cwd=os.path.dirname(prog),
                       capture_output=True, text=True, timeout=600, env=dict(os.environ, NIGREDO_HOME=HOME))
    tr, interp = [], '-'
    if os.path.exists(tf):
        ls = open(tf).read().splitlines()
        tr = [{k: v for k, v in json.loads(l).items() if k not in SKIP} for l in ls]
        if ls: interp = json.loads(ls[0]).get('інтерпретатор', '')[:10]
        os.remove(tf)
    for f in glob.glob(tf + '*'): os.remove(f)
    return (p.returncode, p.stdout, p.stderr.replace('/заморожена2/', '/заморожена/'), tr, interp)
progs = sys.argv[1:] or sorted(glob.glob(D + '/*.ngr') + glob.glob(D + '/*/*.ngr'))
progs = [p for p in progs if not os.path.relpath(p, D).startswith(('дім2/', 'home/')) and not os.path.basename(p).startswith('м.')]
for prog in progs:
    prog = os.path.abspath(prog)
    r = {nm: run(cmd, prog, []) for nm, cmd in RUNS}
    a, e, o = r['ат2'], r['ет2'], r['ет1']
    tag = os.path.relpath(prog, D)
    msgs = []
    for i, w in ((0, 'код'), (1, 'stdout'), (2, 'stderr'), (3, 'слід')):
        if a[i] != e[i]: msgs.append(f'АТ≠ЕТ {w}: ат={str(a[i])[:300]!r} ет={str(e[i])[:300]!r}')
        if e[i] != o[i]: msgs.append(f'НОВЕ≠СТАРЕ {w}: нове={str(e[i])[-400:]!r} старе={str(o[i])[-400:]!r}')
    print(f'{tag}: код {e[0]} ат-інтерп {a[4]}' + ('' if msgs else ' — ✓ однаково'))
    for m in msgs: print('   ', m)
