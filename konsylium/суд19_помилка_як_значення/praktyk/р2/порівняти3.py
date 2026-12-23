# порівняння 1.6 (еталон) і 1.7 (еталон, Атанор): вивід, код, події сліду без змінних полів
import subprocess, sys, os, json, pathlib, re
root = pathlib.Path(sys.argv[1])
runners = {'16': ['python3', '-B', '/home/claude/суд19/норма16/interpreter/ngr.py'],
           '17e': ['python3', '-B', '/home/claude/суд19/заморожена3/interpreter/ngr.py'],
           '17a': ['/home/claude/суд19/athanor19']}
SKIP = {'час', 'запуск', 'хеш', 'попередній', 'інтерпретатор', 'версія', 'тривалість', 'дозволи_власника'}
def norm(tr):
    out = []
    for ln in tr.splitlines():
        try: r = json.loads(ln)
        except Exception: out.append(ln); continue
        for k in list(r):
            if k in SKIP: del r[k]
        out.append(json.dumps(r, ensure_ascii=False, sort_keys=True))
    return out
diff = 0; n = 0
for f in sorted(root.rglob('*.ngr')):
    if '/модулі' in str(f) and f.name.startswith('.'): continue
    res = {}
    for k, cmd in runners.items():
        tp = pathlib.Path('/tmp')  # не використовується
        try:
            p = subprocess.run(cmd + [str(f), '--слід', '-', '--кроки', '3000000'], capture_output=True, text=True, timeout=60, cwd=str(f.parent), stdin=subprocess.DEVNULL)
            err = p.stderr
            tr = [l for l in err.splitlines() if l.startswith('{')]
            rest = [l for l in err.splitlines() if not l.startswith('{')]
            rest = [re.sub(r'слід: \S+', 'слід: …', l) for l in rest]
            rest = [l.replace('1.7', '1.x').replace('1.6', '1.x') for l in rest]
            res[k] = (p.returncode, p.stdout, rest, norm('\n'.join(tr)))
        except subprocess.TimeoutExpired:
            res[k] = ('timeout',)
    n += 1
    if res['16'] != res['17e'] or res['17e'] != res['17a']:
        diff += 1
        a, b, c = res['16'], res['17e'], res['17a']
        print('≠', f.relative_to(root), 'коди', a[0], b[0], c[0])
        for i, nm in enumerate(['код', 'stdout', 'stderr', 'слід'][1:], 1):
            if len(a) > i and len(b) > i and a[i] != b[i]: print('   16≠17e', nm, str(a[i])[:300], '|', str(b[i])[:300])
            if len(b) > i and len(c) > i and b[i] != c[i]: print('   17e≠17a', nm, str(b[i])[:300], '|', str(c[i])[:300])
print('програм', n, 'розбіжних', diff)
