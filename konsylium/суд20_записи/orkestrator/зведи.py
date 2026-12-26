#!/usr/bin/env python3
"""Запуск проби на чотирьох виконавцях; порівняння виводу, коду, сліду (без часу/запуску/хешу)."""
import json, os, subprocess, sys, pathlib
D = pathlib.Path(__file__).resolve().parent
ENV = dict(os.environ, NIGREDO_HOME=os.environ.get('NIGREDO_HOME', str(D / 'дім2')))
T = {'е18': [str(D.parent / 'нгр18_еталон.sh')], 'ат18': [str(D.parent / 'ngr18.sh')],
     'е17': [str(D.parent / 'ngr17.sh')], 'алб': [str(D.parent / 'альбедо18.sh')]}
DROP = ('час', 'запуск', 'хеш', 'попередній')
def trace(p, drop_more=()):
    out = []
    if not p.exists(): return None
    for x in p.read_text(encoding='utf-8').splitlines():
        if x.strip():
            d = json.loads(x)
            out.append({k: v for k, v in d.items() if k not in DROP + tuple(drop_more)})
    return out
def run(name, prog, extra=(), who=('е18', 'ат18', 'е17', 'алб')):
    res = {}
    for w in who:
        tf = D / 'сліди2' / f'{name}.{w}.jsonl'
        tf.parent.mkdir(exist_ok=True)
        if tf.exists(): tf.unlink()
        dd = tf.with_name(tf.name + '.дані')
        if dd.is_dir():
            import shutil; shutil.rmtree(dd)
        elif dd.exists(): dd.unlink()
        cmd = T[w] + ['--слід', str(tf), *extra, str(prog)]
        r = subprocess.run(cmd, capture_output=True, text=True, env=ENV, timeout=600)
        res[w] = (r.returncode, r.stdout, r.stderr.strip()[-400:], trace(tf))
    return res
if __name__ == '__main__':
    args = sys.argv[1:]
    extra = []
    if '--' in args:
        i = args.index('--'); extra = args[i+1:]; args = args[:i]
    for prog in args:
        p = pathlib.Path(prog)
        res = run(p.stem, p, extra)
        print(f'=== {p.name} {" ".join(extra)}')
        for w, (c, o, e, t) in res.items():
            interp = t[0].get('інтерпретатор', '')[:30] if t else '-'
            print(f'[{w}] код {c} інт={interp} вивід={o!r} помилка={e[-250:]!r}')
        base = res['е18'][3]
        for w in ('ат18', 'алб'):
            t = res[w][3]
            if t is None or base is None: continue
            strip = lambda tr: [{k: v for k, v in r.items() if k not in ('інтерпретатор',)} for r in tr]
            a, b = strip(base), strip(t)
            if a != b:
                diff = [(i, x, y) for i, (x, y) in enumerate(zip(a, b)) if x != y][:3]
                print(f'  слід {w} ≠ е18: довжини {len(a)}/{len(b)}; {json.dumps(diff, ensure_ascii=False)[:900]}')
            else:
                print(f'  слід {w} = е18 ({len(a)} записів)')
