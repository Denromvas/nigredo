#!/usr/bin/env python3
import subprocess, os, pathlib, json, shutil, sys
D = pathlib.Path(__file__).resolve().parent
ENV = dict(os.environ, NIGREDO_HOME=os.environ.get('NIGREDO_HOME', str(D / 'дім2')))
T = {'е17': str(D.parent / 'ngr17.sh'), 'е18': str(D.parent / 'нгр18_еталон.sh'), 'ат18': str(D.parent / 'ngr18.sh')}
DROP = {'час', 'запуск', 'хеш', 'попередній', 'версія', 'інтерпретатор'}
out = D / 'сліди_сум2'; out.mkdir(exist_ok=True)
def run(w, p):
    tf = out / f'{p.parent.name}_{p.stem}.{w}.jsonl'
    for f in (tf, tf.with_name(tf.name + '.дані')):
        if f.is_dir(): shutil.rmtree(f)
        elif f.exists(): f.unlink()
    r = subprocess.run([T[w], '--слід', str(tf), str(p)], capture_output=True, text=True, env=ENV, cwd=p.parent, timeout=300)
    tr = [{k: v for k, v in json.loads(x).items() if k not in DROP} for x in tf.read_text().splitlines() if x.strip()] if tf.exists() else None
    return r.returncode, r.stdout, r.stderr.strip()[-200:], tr
bad = 0
for p in sorted((D / 'корпус').rglob('*.ngr')):
    if '.тест' in p.name: pass
    rs = {w: run(w, p) for w in T}
    ref = rs['е17']
    for w in ('е18', 'ат18'):
        x = rs[w]
        if x[:3] != ref[:3] or x[3] != ref[3]:
            bad += 1
            what = []
            if x[0] != ref[0]: what.append(f'код {ref[0]}→{x[0]}')
            if x[1] != ref[1]: what.append('вивід')
            if x[2] != ref[2]: what.append(f'stderr {ref[2]!r}→{x[2]!r}')
            if x[3] != ref[3]:
                d = [(i, a, b) for i, (a, b) in enumerate(zip(ref[3] or [], x[3] or [])) if a != b][:1]
                what.append(f'слід {len(ref[3] or [])}/{len(x[3] or [])} {json.dumps(d, ensure_ascii=False)[:300]}')
            print(p.relative_to(D), w, '; '.join(what))
    print(p.relative_to(D), 'код', ref[0], 'інт ат18:', (rs['ат18'][3] or [{}])[0].get('інтерпретатор', '?') if False else '')
print('розбіжностей:', bad)
