import subprocess, sys, os, json, pathlib, re
S = '/home/claude/суд19/суд'
OUT = pathlib.Path('/home/claude/суд19/суд/audytor/р3/порівн')
env = dict(os.environ, NIGREDO_HOME='/home/claude/суд19/суд/audytor/порожній_дім')
RUN = {'16': [f'{S}/ngr16.sh'], '17e': [f'{S}/нгр17_еталон.sh'], '17a': [f'{S}/ngr17.sh']}
SKIP = {'№', 'попередній', 'хеш', 'час', 'версія', 'інтерпретатор', 'запуск', 'тривалість', 'слід'}
def norm_trace(p):
    ev = []
    try:
        for line in pathlib.Path(p).read_text(encoding='utf-8').splitlines():
            r = json.loads(line)
            ev.append({k: v for k, v in r.items() if k not in SKIP})
    except Exception as e:
        return f'ERR {e}'
    return ev
files = [pathlib.Path(a) for a in sys.argv[1:]]
diffs = 0
for i, f in enumerate(files):
    res = {}
    for k, cmd in RUN.items():
        tp = OUT / f'{i}_{k}.jsonl'
        if tp.exists(): tp.unlink()
        try:
            p = subprocess.run(cmd + [f.name, '--слід', str(tp)], cwd=f.parent, env=env, capture_output=True, text=True, timeout=120)
            res[k] = (p.returncode, p.stdout, p.stderr.replace('1.7', 'V').replace('1.6', 'V'), norm_trace(tp) if tp.exists() else None)
        except subprocess.TimeoutExpired:
            res[k] = ('timeout',)
    a, b, c = res['16'], res['17e'], res['17a']
    bad = []
    for name, x in (('17e', b), ('17a', c)):
        if x[:3] != a[:3]: bad.append(f'{name}: вивід/код')
        elif len(x) > 3 and x[3] != a[3]: bad.append(f'{name}: слід')
    if bad:
        diffs += 1
        print('≠', f, bad, 'коди', a[0], b[0], c[0])
        for name, x in (('16', a), ('17e', b), ('17a', c)):
            print('   ', name, repr(x[1][-150:]), repr(x[2][-200:]) if len(x) > 2 else '')
print(f'файлів {len(files)}, розбіжностей {diffs}')
