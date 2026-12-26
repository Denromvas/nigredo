#!/usr/bin/env python3
"""Для кожної проби з ς: --кроки k (1..K) — останній рядок stderr у еталоні р2, еталоні р3 і Атанорі; друкує розбіжні k.
кроки_позиція.py K ПРОБА…"""
import subprocess, sys, os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = {'E_р2': ['python3', '/home/claude/суд20/заморожена2/interpreter/ngr.py'],
      'E_р3': [os.path.join(D, '../нгр18_еталон.sh')], 'A': [os.path.join(D, '../ngr18.sh')]}
K = int(sys.argv[1]); tot = bad = 0
for p in sys.argv[2:]:
    if 'ς' not in open(p, encoding='utf-8', errors='replace').read(): continue
    for k in range(1, K + 1):
        r = {}
        for n, c in EX.items():
            x = subprocess.run(c + ['--кроки', str(k), p], cwd=D, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
            r[n] = (x.returncode, x.stdout, (x.stderr.strip().splitlines() or [''])[-1])
        tot += 1
        if len(set(r.values())) > 1:
            bad += 1; print(f'{p} k={k}: ' + ' | '.join(f'{n} {v[0]} {v[2][:60]}' for n, v in r.items()))
        if r['A'][0] != 1 or 'кроків' not in r['A'][2]: break   # програма вже вкладається в k кроків
print(f'запусків {tot}, розбіжних {bad}')
