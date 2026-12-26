#!/usr/bin/env python3
"""Заморожені сліди корпусу: --повторити на 1.7, е18, ат18 (програма — за полем «програма» в першому записі)."""
import json, os, pathlib, subprocess, sys
D = pathlib.Path(__file__).resolve().parent; K = D.parent
ENV = dict(os.environ, NIGREDO_HOME=str(D / 'дім_сум2'))
ok = bad = 0
for tr in sorted((D / 'корпус' / 'сумісність').rglob('*.jsonl')):
    if 'негативні' in str(tr): continue
    head = json.loads(tr.read_text(encoding='utf-8').splitlines()[0])
    prog = tr.parent / pathlib.PurePosixPath(head.get('програма', '')).name
    for t in ('ngr17.sh', 'нгр18_еталон.sh', 'ngr18.sh'):
        r = subprocess.run([str(K / t), '--повторити', str(tr), str(prog)], capture_output=True, text=True, env=ENV, cwd=tr.parent)
        if r.returncode == 0: ok += 1
        else: bad += 1; print('✗', tr.relative_to(D), t, r.returncode, r.stderr.strip()[-200:])
print('ok', ok, 'bad', bad)
