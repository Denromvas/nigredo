#!/usr/bin/env python3
"""Звірка компілятора з еталоном (і заодно Атанора з еталоном): випадкові програми з цілих, рядків і циклів (те, що компілятор бере), з малими й великими
межами --кроки і --розмір, щоб доходило до помилок. Однакові мають бути код виходу, вивід, текст помилки й записи сліду
(без часу, запуску, виконавця, хешів і запису господаря «ізоляція»). Програми, яких компілятор не бере (код 120), і запуски,
де модуль віддав програму ядру (120 під час виконання: ціле понад 64 біти), — лічаться окремо.

Запуск: python3 albedo/компілятор/звірити.py [програм=300] [зерно=1]
"""
import concurrent.futures as cf
import json
import os
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ATH = os.environ.get('NGR_ATANOR', str(HERE.parent.parent / 'athanor/target/x86_64-unknown-linux-gnu/release/athanor'))
REF = [sys.executable, str(HERE.parent.parent / 'interpreter/ngr.py')]
HOST = HERE.parent / 'хост.mjs'
COMP = HERE / 'компілятор.py'
SKIP = ('хеш', 'попередній', 'час', 'запуск', 'інтерпретатор')


def num(v):
    return f'¯{-v}' if v < 0 else str(v)


class G:
    def __init__(self, r):
        self.r, self.ints, self.strs, self.lists, self.fns = r, [], [], [], []

    def int_e(self, d, loc=()):
        r = self.r
        names = list(loc) + self.ints
        k = r.random()
        if d <= 0 or k < 0.25:
            if names and r.random() < 0.6:
                return r.choice(names)
            return num(r.choice([0, 1, 2, 3, 7, 10, 255, 1000, -5, 2 ** 31, 2 ** 62, -(2 ** 62), 9223372036854775807, r.randint(-50, 50)]))
        if k < 0.55:
            g = r.choice('＋－×‰＋×')
            return f'{g} {self.int_e(d - 1, loc)} {self.int_e(d - 1, loc)}'
        if k < 0.62:
            return f'ρ {self.str_e(d - 1, loc)}'
        if k < 0.68:
            a = r.randint(-3, 5)
            return f'∫ …{num(a)} {num(a + r.randint(-1, 40))} λi {self.int_e(d - 1, ("i",) + tuple(loc))}'
        if k < 0.74 and self.fns:
            f = r.choice(self.fns)
            return f'Σ …1 {r.randint(0, 30)} {self.int_e(d - 1, loc)} ∘{f}'
        if k < 0.80:
            return f'¿ {self.bool_e(d - 1, loc)} {self.int_e(d - 1, loc)} {self.int_e(d - 1, loc)}'
        if k < 0.86:
            return f'§ {self.list_e(d - 1, loc)} {num(r.randint(-3, 4))}'
        if k < 0.92 and self.fns:
            return f'{r.choice(self.fns)} {self.int_e(d - 1, loc)} {self.int_e(d - 1, loc)}'
        if k < 0.96:
            n = r.randint(0, 50)
            return f'§ ↻ 【0 1】 λs ≤ §s 0 {n} λs 【＋ §s 0 1 ‰ ＋ × §s 1 3 §s 0 1000】 1'
        return self.int_e(0, loc)

    def str_e(self, d, loc=()):
        r = self.r
        k = r.random()
        if d <= 0 or k < 0.4:
            if self.strs and r.random() < 0.4:
                return r.choice(self.strs)
            return r.choice(['「」', '「a」', '「док-」', '「привіт」', '「Σ і ∘」', '「x y」', '「ґ」', '「" \\\\ 」', '「😀」'])
        if k < 0.7:
            return f'σ {self.int_e(d - 1, loc)}'
        return f'＋ {self.str_e(d - 1, loc)} {self.str_e(d - 1, loc)}'

    def bool_e(self, d, loc=()):
        r = self.r
        if r.random() < 0.8:
            return f'{r.choice("＝≠‹›≤≥")} {self.int_e(d - 1, loc)} {self.int_e(d - 1, loc)}'
        return f'{r.choice("＝≠")} {self.str_e(d - 1, loc)} {self.str_e(d - 1, loc)}'

    def list_e(self, d, loc=()):
        r = self.r
        if self.lists and r.random() < 0.3:
            return r.choice(self.lists)
        if r.random() < 0.5:
            return '【' + ' '.join(self.int_e(d - 1, loc) for _ in range(r.randint(0, 4))) + '】'
        a = r.randint(-3, 3)
        return f'…{num(a)} {num(a + r.randint(-1, 6))}'

    def program(self, k):
        r = self.r
        lines = [f'🜂 「звірка {k}: ∫ Σ ↻ σ ρ」 【】']
        for i in range(r.randint(0, 2)):
            name = f'крок{i}'
            lines.append(f'← {name} Λa b {self.int_e(2, ("a", "b"))}')
            self.fns.append(name)
        for i in range(r.randint(0, 3)):
            kind = r.random()
            name = f'з{i}'
            if kind < 0.5:
                lines.append(f'← {name} {self.int_e(2)}')
                self.ints.append(name)
            elif kind < 0.8:
                lines.append(f'← {name} {self.str_e(2)}')
                self.strs.append(name)
            else:
                lines.append(f'← {name} {self.list_e(2)}')
                self.lists.append(name)
        for _ in range(r.randint(1, 4)):
            what = r.random()
            e = self.int_e(3) if what < 0.5 else self.str_e(3) if what < 0.7 else self.bool_e(3) if what < 0.85 else self.list_e(2)
            lines.append(f'» {e}')
        return '\n'.join(lines) + '\n'


def records(p):
    out = []
    for line in open(p, encoding='utf-8'):
        j = json.loads(line)
        if j['подія'] == 'ізоляція':
            continue
        for k in SKIP:
            j.pop(k, None)
        out.append(j)
    for i, j in enumerate(out):
        j['№'] = i + 1
    return out


def run(pre, post, cwd, env):
    t = pathlib.Path(tempfile.mkdtemp(dir=cwd)) / 'с.jsonl'
    r = subprocess.run(pre + ['--слід', str(t)] + post, capture_output=True, text=True, cwd=cwd, env=env, timeout=120)
    try:
        rs = records(t)
    except FileNotFoundError:
        rs = None
    return r.returncode, r.stdout, r.stderr.strip(), rs


def one(args):
    k, seed = args
    r = random.Random(seed)
    src = G(r).program(k)
    limits = r.choice([[], [], ['--кроки', str(r.randint(1, 400))], ['--розмір', str(r.randint(1, 60))], ['--кроки', str(r.randint(20, 3000)), '--розмір', str(r.randint(5, 200))]])
    with tempfile.TemporaryDirectory(prefix='звірка-') as d:
        p = pathlib.Path(d) / 'п.ngr'
        p.write_text(src, encoding='utf-8')
        (pathlib.Path(d) / 'дім').mkdir()
        (pathlib.Path(d) / 'дім/дозволи.json').write_text('{"дозволено": []}', encoding='utf-8')
        env = dict(os.environ, NIGREDO_HOME=str(pathlib.Path(d) / 'дім'))
        c = subprocess.run([sys.executable, str(COMP), str(p), '-o', str(pathlib.Path(d) / 'п.wasm')], capture_output=True, text=True, env=env)
        if c.returncode == 120:
            return k, 'не бере', c.stderr.strip()[-120:], src
        if c.returncode:
            return k, 'збій компілятора', c.stderr[-800:], src
        a = run(REF + limits, [str(p)], d, env)
        b = run(['node', str(HOST), *limits], [str(pathlib.Path(d) / 'п.wasm'), str(p)], d, env)
        at = run([ATH, *limits], [str(p)], d, env)
        note = '' if at == a else ' (Атанор розійшовся з еталоном)'
        if b[0] == 120:
            return k, 'віддав ядру' + note, b[2][-100:], src
        if a != b:
            diff = [(i, x, y) for i, (x, y) in enumerate(zip(a, b)) if x != y]
            return k, 'РОЗБІЖНІСТЬ', repr(diff)[:1500], src + f'\n# межі: {limits}'
        return k, 'збіг' + note, '', src + f'\n# межі: {limits}' if note else ''


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    seed0 = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    stats, shown = {}, 0
    with cf.ThreadPoolExecutor(4) as ex:
        for k, what, info, src in ex.map(one, [(i, seed0 + i) for i in range(n)]):
            stats[what] = stats.get(what, 0) + 1
            if what.endswith('(Атанор розійшовся з еталоном)') and not os.path.exists('/tmp/атанор-розійшовся.txt'):
                pathlib.Path('/tmp/атанор-розійшовся.txt').write_text(src, encoding='utf-8')
            if what in ('РОЗБІЖНІСТЬ', 'збій компілятора') and shown < 6:
                shown += 1
                print(f'✗ {what} #{k}:\n{src}\n{info}\n', flush=True)
    print(f'програм: {n}; ' + '; '.join(f'{k}: {v}' for k, v in sorted(stats.items())))
    sys.exit(1 if stats.get('РОЗБІЖНІСТЬ') or stats.get('збій компілятора') else 0)


if __name__ == '__main__':
    main()
