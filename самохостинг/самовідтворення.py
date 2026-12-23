#!/usr/bin/env python3
"""Самовідтворення (самохостинг, крок 7): інтерпретатор Nigredo на Nigredo виконує сам себе.

`самовідтворення.ngr` читає лексер, парсер, типи й виконавець мовою Nigredo з теки вхід/ і розбирає їх ними ж самими: кількість
токенів, інструкцій, розмір дерева, помилки типів. Його запускають на рівнях:

  0 — еталон (interpreter/ngr.py) і Атанор напряму;
  1 — Атанор виконує виконати.ngr, а той на дереві — самовідтворення.ngr;
  2 — Атанор виконує виконати.ngr, той — ще раз виконати.ngr (інтерпретатор виконує сам себе), а той — самовідтворення.ngr;
  … і так далі (--рівні N).

Вивід на всіх рівнях має бути той самий, що в еталона. Гість читає файли від своєї теки, а лежить у вхід/ теки хазяїна, тож кожен
рівень має свою вхід/ на один рівень глибше; власник дає читати лише верхню вхід/.

  python3 самохостинг/самовідтворення.py [--рівні 2] [--виконавець КОМАНДА]

Вихід: 0 — усі рівні дали той самий вивід, що еталон; 1 — ні."""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
NGR = next((str(p) for p in sorted((ROOT / 'athanor' / 'target').glob('*/release/athanor'), key=os.path.getmtime, reverse=True)), 'ngr')
REF = [sys.executable, str(ROOT / 'interpreter' / 'ngr.py')]
CODE = ['лексер.ngr', 'парсер.ngr', 'типи.ngr', 'читання.ngr', 'виконавець.ngr', 'виконати.ngr', 'самовідтворення.ngr']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--рівні', type=int, default=2)
    ap.add_argument('--виконавець', default='', help='команда запуску замість Атанора, через пробіл')
    a = ap.parse_args()
    cmd = a.виконавець.split() or [NGR]
    work = pathlib.Path(tempfile.mkdtemp(prefix='самовідтворення-'))
    try:
        home = work / 'власник'
        home.mkdir()
        (home / 'дозволи.json').write_text(json.dumps({'дозволено': [f'файл.читати:{work / "вхід"}']}, ensure_ascii=False))
        env = dict(os.environ, NIGREDO_HOME=str(home))
        d = work
        for _ in range(a.рівні + 2):                 # тека програми й вхід/ кожного рівня
            d.mkdir(exist_ok=True)
            for n in CODE:
                shutil.copy(HERE / n, d / n)
            d = d / 'вхід'
        # межі кроків і розміру — ті самі на всіх рівнях: типи виконавця.ngr уже не вкладаються в типові 10 млн кроків
        big = ['--кроки', str(10 ** 12), '--розмір', str(10 ** 9)]
        runs = [('еталон', [*REF, *big, 'самовідтворення.ngr']), ('Атанор', [*cmd, *big, 'самовідтворення.ngr'])]
        for r in range(1, a.рівні + 1):
            runs.append((f'рівень {r}', [*cmd, *big,
                                         'виконати.ngr', '--', *['виконати.ngr'] * (r - 1), 'самовідтворення.ngr']))
        want, bad = None, 0
        for name, c in runs:
            t = time.time()
            p = subprocess.run(c, cwd=work, env=env, capture_output=True, text=True)
            out = p.stdout + (f'\n[код {p.returncode}] {p.stderr.strip()}' if p.returncode else '')
            same = want is None or out == want
            print(f'{"✓" if same else "✗"} {name}: {time.time() - t:.1f} с' + ('' if same else f'\n{out}'), flush=True)
            if want is None:
                want = out
                print(out.rstrip())
            bad += not same
        return 1 if bad else 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())
