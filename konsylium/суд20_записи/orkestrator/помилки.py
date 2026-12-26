#!/usr/bin/env python3
import subprocess, os, pathlib, sys
D = pathlib.Path(__file__).resolve().parent
ENV = dict(os.environ, NIGREDO_HOME=os.environ.get('NIGREDO_HOME', str(D / 'дім2')))
CASES = [l for l in open(sys.argv[1], encoding='utf-8').read().split('\n===\n') if l.strip()]
for i, src in enumerate(CASES):
    p = D / 'пом' / f'{pathlib.Path(sys.argv[1]).stem}_{i:02d}.ngr'
    p.write_text('🜂\n' + src.strip('\n') + '\n', encoding='utf-8')
    outs = []
    for w, t in (('е18', 'нгр18_еталон.sh'), ('ат18', 'ngr18.sh')):
        r = subprocess.run([str(D.parent / t), str(p)], capture_output=True, text=True, env=ENV)
        outs.append((w, r.returncode, (r.stdout.strip() + ' | ' + r.stderr.strip())[-330:]))
    same = outs[0][1:] == outs[1][1:]
    print(f'--- [{i:02d}] {src.strip()!r}')
    for w, c, o in (outs[:1] if same else outs):
        print(f'   {w if not same else "обидва"} код {c}: {o}')
