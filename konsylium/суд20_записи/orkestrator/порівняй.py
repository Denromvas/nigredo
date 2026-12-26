#!/usr/bin/env python3
"""Порівняти сліди двох проб (форма й літерал) на кожному виконавці; без програми/sha256/часу."""
import sys, json, pathlib
D = pathlib.Path(__file__).resolve().parent / 'сліди2'
a, b = sys.argv[1], sys.argv[2]
DROP = ('час', 'запуск', 'хеш', 'попередній', 'програма', 'sha256')
for w in ('е18', 'ат18', 'алб'):
    fa, fb = D / f'{a}.{w}.jsonl', D / f'{b}.{w}.jsonl'
    if not fa.exists() or not fb.exists():
        print(w, 'немає сліду'); continue
    ta = [{k: v for k, v in json.loads(x).items() if k not in DROP} for x in fa.read_text().splitlines() if x.strip()]
    tb = [{k: v for k, v in json.loads(x).items() if k not in DROP} for x in fb.read_text().splitlines() if x.strip()]
    if ta == tb:
        print(w, 'однакові', len(ta), 'записів')
    else:
        d = [(i, x, y) for i, (x, y) in enumerate(zip(ta, tb)) if x != y][:3]
        print(w, 'РІЗНІ', len(ta), len(tb), json.dumps(d, ensure_ascii=False)[:1500])
