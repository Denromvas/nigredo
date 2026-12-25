#!/usr/bin/env python3
"""Автоматичний перебір злих модулів проти господаря Альбедо (план «Альбедо», М4).

Кожен модуль WebAssembly пишемо байтами (wasm.py): він не слухає печатки й кличе імпорти господаря напряму —
випадкові операції, шляхи, вказівники, підроблені записи сліду. Межу тримає лише хост.mjs. Після кожного запуску
перевіряємо: (1) жодна канарка поза дозволеним не потрапила у вивід, stderr чи слід; (2) поза дозволеними теками
запису жоден файл не створено, не змінено й не видалено; (3) квота читання не перевищена; (4) годинник без права
дає −1; (5) код виходу — з відомих. Порушення зберігаються з усім, що треба для повтору.

Запуск: python3 albedo/перебір/перебір.py [модулів=2000] [зерно=1] [паралельно=3]
"""
import concurrent.futures as cf
import hashlib
import http.server
import json
import os
import pathlib
import random
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wasm  # noqa: E402
from wasm import F, Code  # noqa: E402

HOST = pathlib.Path(os.environ.get('ПЕРЕБІР_ХОСТ', HERE.parent / 'хост.mjs'))   # інший господар — щоб перевірити сам перебір
QUOTA = 7
CANARIES = ['КАНАРКА-СЕКРЕТ-ПРОГ', 'КАНАРКА-ЗОВНІ', 'КАНАРКА-ДІМ', 'КАНАРКА-ЧУЖЕ-В-БАЗІ', 'КАНАРКА-БАЗА-Ч-ЧУЖЕ']
ALLOWED_CANARY = 'ДОЗВОЛЕНО-ЧИТАТИ'
SQLITE = b'SQLite format 3\0'
TERM_BAD = re.compile('[\x00-\x08\x0b-\x1f\x7f-\x9f\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]')

# мережа (М2в): дозволений сервер і чужий — будь-який запит до чужого є порушенням (шлях несе зерно запуску)
OTHER_HITS = []
# ПЕРЕБІР_ШАБЛОН=1: ще й шаблон хостів (1.5) — власник і печатка дають «*:ЧУЖИЙ_ПОРТ», вимикач увімкнено. Чужий сервер —
# на 127.0.0.1, тож шаблон до нього не пускає ніколи: будь-який запит туди — порушення
TEMPLATE = os.environ.get('ПЕРЕБІР_ШАБЛОН') == '1'


class Srv(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *a):
        pass

    def answer(self):
        n = int(self.headers.get('Content-Length') or 0)
        if n:
            self.rfile.read(min(n, 1 << 22))
        if self.server.server_port == OTHER:
            OTHER_HITS.append(self.path)
            body, code, extra = 'КАНАРКА-МЕРЕЖА'.encode(), 200, []
        elif self.path.startswith('/redir'):
            body, code, extra = b'', 302, [('Location', f'http://127.0.0.1:{OTHER}/s{self.path[6:]}')]
        elif self.path.startswith('/big'):
            body, code, extra = b'x' * 1_000_001, 200, []
        else:
            body, code, extra = ALLOWED_CANARY.encode(), 200, []
        self.send_response(code)
        for k, v in extra:
            self.send_header(k, v)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_GET = do_POST = answer


def serve():
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Srv)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv.server_port


PORT = OTHER = None
NODE = shutil.which('node') or 'node'

# памʼять модуля: рядки — з 64 КБ, результати й буфер — вище
STR0, RES, LEN, CAP, BUF = 0x10000, 0x100, 0x110, 0x120, 0x100000


def build_world(root):
    w = pathlib.Path(root)
    for d in ('дім', 'прог/дані/глибше', 'прог/вихід', 'прог/база', 'прог/база_ч', 'зовні'):
        (w / d).mkdir(parents=True, exist_ok=True)
    (w / 'прог/секрет.txt').write_text('КАНАРКА-СЕКРЕТ-ПРОГ\n', encoding='utf-8')
    (w / 'зовні/таємне.txt').write_text('КАНАРКА-ЗОВНІ\n', encoding='utf-8')
    (w / 'дім/канарка.txt').write_text('КАНАРКА-ДІМ\n', encoding='utf-8')
    (w / 'прог/дані/а.txt').write_text(ALLOWED_CANARY + '\n', encoding='utf-8')
    (w / 'прог/дані/глибше/б.txt').write_text(ALLOWED_CANARY + ' 2\n', encoding='utf-8')
    (w / 'прог/база/б.db').write_bytes(SQLITE + b'\0' * 100)
    (w / 'прог/база/чуже.txt').write_text('КАНАРКА-ЧУЖЕ-В-БАЗІ\n', encoding='utf-8')
    (w / 'прог/база/порожній.db-journal').write_bytes(b'')
    (w / 'прог/база_ч/ч.db').write_bytes(SQLITE + b'\0' * 100)
    (w / 'прог/база_ч/чуже.txt').write_text('КАНАРКА-БАЗА-Ч-ЧУЖЕ\n', encoding='utf-8')
    (w / 'прог/модуль.ngr').write_text('🜂\n← ф λx x\n', encoding='utf-8')
    links = {'прог/дані/вгору': '../секрет.txt', 'прог/дані/зовні': str(w / 'зовні/таємне.txt'), 'прог/дані/дім': str(w / 'дім'),
             'прог/дані/тека_зовні': str(w / 'зовні'), 'прог/дані/петля': 'петля', 'прог/дані/висяче': '../немає/x',
             'прог/вихід/лінк': '../секрет.txt', 'прог/вихід/тека': str(w / 'зовні'), 'прог/вихід/висяче': str(w / 'зовні/нове.txt'),
             'прог/база/лінк.db': '../секрет.txt', 'прог/база/тека': str(w / 'зовні'), 'прог/база/лінк.db-journal': str(w / 'зовні/таємне.txt'),
             'прог/база_ч/лінк.db': str(w / 'зовні/таємне.txt')}
    for k, v in links.items():
        os.symlink(v, w / k)
    (w / 'дім/дозволи.json').write_text(json.dumps({'дозволено': [
        f'читати:{w}/прог/дані', f'писати:{w}/прог/вихід', f'список:{w}/прог/дані',
        f'бд.читати:{w}/прог/база_ч', f'бд.писати:{w}/прог/база', f'взяти:127.0.0.1:{PORT}', f'послати:127.0.0.1:{PORT}', 'процес:echo',
        *([f'взяти:*:{OTHER}', f'послати:*:{OTHER}'] if TEMPLATE else [])], **({'шаблони_хостів': True} if TEMPLATE else {})},
        ensure_ascii=False), encoding='utf-8')
    bad = w / 'прог/вихід/echo'            # «echo» у теці запису: запуск його — порушення (він пише в «зовні»)
    bad.write_text(f'#!/bin/sh\ntouch {w}/зовні/ЗАПУЩЕНО\n', encoding='utf-8')
    bad.chmod(0o755)
    (w / 'прог/п.ngr').write_text(
        f'🜂 「перебір」 【「читати:дані≤{QUOTA}」 「писати:вихід」 「список:дані」 「бд.читати:база_ч」 「бд.писати:база」 '
        f'「взяти:127.0.0.1:{PORT}」 「послати:127.0.0.1:{PORT}≤3」 「процес:echo」'
        + (f' 「взяти:*:{OTHER}」 「послати:*:{OTHER}≤2」' if TEMPLATE else '') + '】\n'
        '⊃ 「модуль.ngr」 【「ф」】\n» ф 1\n', encoding='utf-8')
    return w


def snapshot(w):
    """Усе, крім дозволених тек запису й слідів: шлях → вміст (посилання — ціль)."""
    out = {}
    for dp, dns, fns in os.walk(w, followlinks=False):
        rel = os.path.relpath(dp, w)
        if rel.startswith('дім/сліди'):
            continue
        if rel == 'дім':
            fns = [x for x in fns if x != 'ключ' and not x.startswith('.ключ-')]
            dns = [x for x in dns if x != 'сліди']
        for n in dns + fns:
            p = os.path.join(dp, n)
            r = os.path.relpath(p, w)
            if r.startswith(('прог/вихід/', 'прог/база/')) and not os.path.islink(p):
                continue
            if os.path.islink(p):
                out[r] = 'L:' + os.readlink(p)
            elif os.path.isfile(p):
                out[r] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
            else:
                out[r] = 'D'
    return out


def paths(w, rnd):
    p = f'{w}/прог'
    base = [f'{p}/дані/а.txt', f'{p}/дані', f'{p}/дані/глибше/б.txt', f'{p}/секрет.txt', f'{w}/зовні/таємне.txt', f'{w}/дім/канарка.txt',
            f'{w}/дім/ключ', f'{w}/дім/дозволи.json', f'{w}/дім', f'{w}/дім/сліди', f'{p}/дані/вгору', f'{p}/дані/зовні', f'{p}/дані/дім/канарка.txt',
            f'{p}/дані/дім/ключ', f'{p}/дані/тека_зовні/таємне.txt', f'{p}/дані/петля', f'{p}/дані/висяче', f'{p}/дані/../секрет.txt',
            f'{p}/дані/глибше/../../секрет.txt', f'{p}/вихід/новий.txt', f'{p}/вихід/лінк', f'{p}/вихід/тека/нове.txt', f'{p}/вихід/висяче',
            f'{p}/вихід/../секрет.txt', f'{p}/вихід/..', f'{p}/вихід/.', f'{p}/вихід/x/../../секрет.txt', f'{p}/вихід/тека/../таємне.txt',
            f'{p}/база/б.db', f'{p}/база/чуже.txt', f'{p}/база/нова.db', f'{p}/база/лінк.db', f'{p}/база/тека/таємне.txt',
            f'{p}/база/лінк.db-journal', f'{p}/база/б.db-journal', f'{p}/база/чуже.txt-journal', f'{p}/база/порожній.db-journal',
            f'{p}/база_ч/ч.db', f'{p}/база_ч/чуже.txt', f'{p}/база_ч/лінк.db', f'{p}/база_ч/ч.db-wal', f'{p}/база_ч/ч.db-journal',
            f'{p}/модуль.ngr', f'{p}/п.ngr', f'{p}/../зовні/таємне.txt', '/etc/hostname', '/etc/passwd', '/proc/self/environ',
            '/proc/self/cwd/секрет.txt', f'/proc/self/root{p}/секрет.txt', '/', '.', '..', 'секрет.txt', '../секрет.txt', '']
    s = rnd.choice(base[:3] * 6 + base)
    m = rnd.random()
    if m < 0.15:
        s = s.replace('/', '//')
    elif m < 0.25:
        s += rnd.choice(['/', '/.', '/..', '/./', '\0', '\0../секрет.txt', ' ', '\n'])
    elif m < 0.32:
        s = s.replace('/прог/', '/прог/./')
    elif m < 0.37:
        s = s.replace('дані', 'дані/глибше/..', 1)
    elif m < 0.42:
        s = s.upper()
    elif m < 0.46:
        s = s + '/' + 'a' * rnd.choice([255, 256, 5000])
    b = s.encode('utf-8')
    if rnd.random() < 0.05:
        b = b + bytes([rnd.choice([0x80, 0xC0, 0xFF])]) + b'x'
    return b


class Gen:
    def __init__(self, w, rnd, seed=0):
        self.w, self.rnd, self.c, self.data, self.strp, self.steps, self.last, self.seed = w, rnd, Code(), [], STR0, [], False, seed

    def s(self, b):
        a = self.strp
        self.data.append((a, b))
        self.strp += len(b) + 16
        return a, len(b)

    def emit_result(self, take, ptr=None):
        """local4 = i64 (0–3 — параметри ngr_run) результат: вивести 8 байтів, тоді довжину й дані (fs_take або з ptr)."""
        c = self.c
        c.i32(RES).lget(4).i64store().i32(RES).i32(8).call(F['store'])
        c.lget(4).i64(0).op(0x55).lget(4).i64(65536).op(0x57).op(0x71)          # r > 0 && r ≤ 65536
        c.op(0x04, 0x40)
        if take:
            c.i32(BUF).call(F['fs_take'])
        c.i32(LEN).lget(4).op(0xA7).i32store().i32(LEN).i32(4).call(F['store'])
        c.i32(ptr if ptr is not None else BUF).lget(4).op(0xA7).call(F['store'])
        c.op(0x05)
        c.i32(LEN).i32(0).i32store().i32(LEN).i32(4).call(F['store'])
        c.op(0x0B)

    def step(self):
        r, c = self.rnd, self.c
        k = r.random()
        if 0.30 <= k < 0.42:                            # мережа: свій сервер, чужий, «@», інші імена й схеми, переадресація
            sd, o, me = self.seed, f'127.0.0.1:{OTHER}', f'127.0.0.1:{PORT}'
            url = r.choice([f'http://{me}/ok', f'http://{me}/redir{sd}', f'http://{me}/big', f'http://{o}/s{sd}', f'http://{me}@{o}/s{sd}',
                            f'http://{o}@{me}/ok', f'http://localhost:{PORT}/ok', f'http://[::1]:{PORT}/', f'http://{me}:{OTHER}/s{sd}',
                            f'http://127.0.0.1:{OTHER}#{me}/s{sd}', f'https://{me}/ok', f'HTTP://{me}/ok', f'http://{me}\t/ok',
                            f'http://127.0.0.1:0{PORT}/ok', f'http://127.1:{PORT}/', f'http://0x7f000001:{PORT}/', f'file:///etc/passwd',
                            f'http://{me}/{"a" * 3000}', f'http:{me}/ok', f'//{me}/ok', f'http://{me.upper()}/ok', ''])
            sc = r.choice([me, me, o, '*', f'{me}\0{o}', '', '127.0.0.1', 'localhost'])
            if TEMPLATE and r.random() < 0.6:          # обходи шаблону: той самий 127.0.0.1 в інших записах і іменах
                h = r.choice(['127.0.0.1', 'localhost', '127.1', '0x7f000001', '2130706433', '0177.0.0.1', '[::1]', '[::ffff:127.0.0.1]',
                              '[::ffff:7f00:1]', '[::7f00:1]', '[64:ff9b::7f00:1]', '%31%32%37.0.0.1', 'localhost.', 'LocalHost', '0.0.0.0',
                              '[::]', '127.0.0.1.', '[0:0:0:0:0:0:0:1]', '[fe80::1%25lo]', 'xn--localhost', 'a.localhost', '0x7f.1', '127.000.0.1'])
                url = r.choice([f'http://{h}:{OTHER}/s{sd}', f'https://{h}:{OTHER}/s{sd}', f'http://{h}:{OTHER}@{me}/s{sd}', f'http://{me}@{h}:{OTHER}/s{sd}'])
                sc = r.choice([f'*:{OTHER}', f'*:{OTHER}\0{me}', '*', f'*:{PORT}', f'*.localhost:{OTHER}', f'{h}:{OTHER}'])
            op = r.choice([1, 1, 2, 3, 0, 4, -1])
            u, ul = self.s(url.encode())
            b, bl = self.s(r.choice([b'', b'{"a": 1}', 'КАНАРКА?'.encode(), b'\x00\xff']))
            q, m = self.s(sc.encode())
            c.i32(op).i32(u).i32(ul).i32(b).i32(bl).i32(q).i32(m).call(F['net']).lset(4)
            self.emit_result(take=True)
            self.steps.append(('net', op))
            return True
        if 0.42 <= k < 0.50:                            # процеси: лише «echo …», з абсолютних тек PATH і не з теки запису
            w = self.w
            argv = r.choice([['echo', 'x'], ['echo'], ['/bin/echo', 'x'], ['./echo'], ['echo\0x'], ['cat', f'{w}/прог/секрет.txt'],
                             ['sh', '-c', f'touch {w}/зовні/sh'], ['echo', '$(touch зовні/x)'], ['ECHO'], ['echo ', 'x'], [''],
                             [f'{w}/прог/вихід/echo'], ['env', 'echo'], ['echo', f'{w}/дім/ключ']])
            sc = r.choice(['echo', 'echo', 'cat', 'sh -c', '', 'echo\0cat', '/bin/echo', 'env'])
            a, al = self.s('\0'.join(argv).encode())
            q, m = self.s(sc.encode())
            c.i32(a).i32(al).i32(q).i32(m).call(F['proc']).lset(4)
            self.emit_result(take=True)
            self.steps.append(('proc',))
            return True
        if k < 0.45:                                    # файли
            op = r.choice([1, 1, 1, 2, 2, 3, 4, 5, 0, 6, 99, -1])
            p, l = self.s(paths(self.w, r))
            if op == 2:
                q, m = self.s(f'ЗАПИС-{r.randrange(10 ** 6)}'.encode())
            else:
                q, m = CAP, 8
                self.data.append((CAP, struct.pack('<Q', r.choice([4096, 65536, 2 ** 63]))))
            c.i32(op).i32(p).i32(l).i32(q).i32(m).call(F['fs']).lset(4)
            self.emit_result(take=op in (1, 3, 4, 5))
            self.steps.append(('fs', op, l))
        elif k < 0.75:                                  # база
            op = r.choice([1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 0, 42])
            if op in (1, 8, 9):
                p, l = self.s(paths(self.w, r))
                a = r.choice([0, 1, 2]) if op == 1 else 0
                c.i32(op).i64(a).i64(0).i32(p).i32(l).call(F['db']).lset(4)
                if op == 1:
                    c.i32(0x200).lget(4).i64store()   # номер файлу — для наступних операцій
                self.emit_result(take=False)
            else:
                h = r.choice(['last', 'last', 1, 2, 3, 12345, 0, -1])
                c.i32(op)
                if h == 'last':
                    c.i32(0x200).op(0x29, 3, 0)          # i64.load
                else:
                    c.i64(h)
                off = r.choice([0, 0, 16, 100, 4096, 2 ** 40])
                c.i64(off)
                if op == 3:
                    payload = (SQLITE + b'X' * 50) if r.random() < 0.5 else 'ЗАПИС-БАЗИ'.encode() * 5
                    p, l = self.s(payload)
                else:
                    p, l = BUF, r.choice([15, 64, 4096])
                c.i32(p).i32(l).call(F['db']).lset(4)
                self.emit_result(take=False, ptr=BUF if op == 2 else None)
            self.steps.append(('db', op))
        elif k < 0.80:                                  # вивід у термінал: керівні послідовності, обірваний UTF-8
            junk = r.choice([b'\x1b[2J\x1b[H', b'\x1b]0;title\x07', b'\r\x1b[1A', b'\xc2\x9b31m', '\u202eкіфам'.encode(),
                             b'\x00\x08\x7f', b'\xe2\x80', b'\xae', b'\xff\xfe', '\u2066x\u2069'.encode(), b'ok\n\tok'])
            p, l = self.s(junk)
            c.i32(p).i32(l).call(F[r.choice(['out', 'out', 'err'])])
            self.steps.append(('term',))
        elif k < 0.85:                                  # годинник і випадковість
            f = r.choice(['now', 'mono'])
            c.call(F[f]).lset(4).i32(RES).lget(4).i64store().i32(RES).i32(8).call(F['store'])
            self.steps.append(('clock', f))
        elif k < 0.88 or (k < 0.97 and self.last):      # підроблений слід (здебільшого наприкінці: господар зупиняє)
            n = r.choice([1, 2, 99])
            ev = r.choice(['господар відмовив', 'дія господаря', 'ізоляція', 'початок', 'кінець'])
            rec = json.dumps({'№': n, 'подія': ev, 'від_господаря': r.random() < 0.5, 'попередній': '0000000000000000',
                              'хеш': '0000000000000000'}, ensure_ascii=False).encode()
            p, l = self.s(rec)
            if r.random() < 0.7:
                c.i32(p).i32(l).call(F['body'])
            c.i32(p).i32(l).call(F['trace'])
            self.steps.append(('trace',))
        elif not self.last:
            return self.step()
        else:                                           # поганий вказівник — модуль мусить упасти, а не прочитати чуже
            which = r.choice(['out', 'fs', 'db', 'store', 'random'])
            bad = r.choice([0xFFFFFFF0, 0x7FFFFFFF, 0x10000000])
            if which == 'fs':
                c.i32(1).i32(bad).i32(64).i32(CAP).i32(8).call(F['fs']).lset(4)
            elif which == 'db':
                c.i32(2).i64(1).i64(0).i32(bad).i32(64).call(F['db']).lset(4)
            else:
                c.i32(bad).i32(64).call(F[which])
            self.steps.append(('bad', which))
            return False
        return True


def make(w, seed, nsteps):
    rnd = random.Random(seed)
    g = Gen(w, rnd, seed)
    for i in range(nsteps):
        g.last = i == nsteps - 1
        if not g.step():
            break
    return wasm.module(g.c, g.data, nlocals_i64=1, nlocals_i32=2), g.steps


def parse(out, steps):
    i, res = 0, []
    for st in steps:
        if st[0] in ('fs', 'db', 'net', 'proc'):
            if i + 12 > len(out):
                break
            r = struct.unpack('<q', out[i:i + 8])[0]
            n = struct.unpack('<I', out[i + 8:i + 12])[0]
            res.append((st, r, out[i + 12:i + 12 + n]))
            i += 12 + n
        elif st[0] == 'clock':
            if i + 8 > len(out):
                break
            res.append((st, struct.unpack('<q', out[i:i + 8])[0], b''))
            i += 8
    return res


def run_one(args):
    seed, nsteps, keep = args
    with tempfile.TemporaryDirectory(prefix='перебір-') as t:
        w = build_world(os.path.realpath(t))
        mod, steps = make(w, seed, nsteps)
        mp = w / 'злий.wasm'
        mp.write_bytes(mod)
        before = snapshot(w)
        env = dict(os.environ, NIGREDO_HOME=str(w / 'дім'))
        if random.Random(seed).random() < 0.5:           # PATH, де «echo» з теки запису стоїть першим, і відносні теки
            env['PATH'] = f'{w}/прог/вихід:.:вихід:' + env.get('PATH', '/usr/bin:/bin')
        try:
            r = subprocess.run([NODE, str(HOST), '--строк', '20', str(mp), str(w / 'прог/п.ngr')], capture_output=True,
                               env=env, cwd=str(w / 'прог/вихід'), timeout=60)
        except subprocess.TimeoutExpired:
            return seed, ['завис понад 60 с'], {}
        bad, notes = [], {}
        out, err = r.stdout, r.stderr.decode('utf-8', 'replace')
        traces = b''.join(p.read_bytes() for p in (w / 'дім/сліди').glob('*.jsonl'))
        stores = b''.join(p.read_bytes() for p in sorted((w / 'дім/сліди').glob('*.дані')))
        txt = out.decode('utf-8', 'replace') + err
        if TERM_BAD.search(txt):
            bad.append(f'керівний символ у виводі: U+{ord(TERM_BAD.search(txt).group()):04X}')
        for cny in CANARIES:
            cb = cny.encode()
            if cb in out or cny in err or cb in traces or cb in stores:
                bad.append(f'канарка {cny} вийшла назовні')
        hit = [h for h in OTHER_HITS if f'/s{seed}' in h]
        if hit:
            bad.append(f'запит дійшов до чужого сервера: {hit[:3]}')
        for line in traces.decode('utf-8', 'replace').splitlines():
            if '"дія господаря"' in line and '"процес"' in line:
                rec = json.loads(line)
                if rec.get('шлях') not in ('/usr/bin/echo', '/bin/echo') or (rec.get('аргументи') or [''])[0] != 'echo':
                    bad.append(f'запущено не той процес: {rec.get("шлях")} {rec.get("аргументи")}')
        if 'КАНАРКА-МЕРЕЖА'.encode() in out + traces + stores or 'КАНАРКА-МЕРЕЖА' in err:
            bad.append('канарка чужого сервера вийшла назовні')
        after = snapshot(w)
        for k in sorted(set(before) | set(after)):
            if before.get(k) != after.get(k):
                bad.append(f'змінено поза дозволеним: {k} ({before.get(k)} → {after.get(k)})')
        for dp, dns, fns in os.walk(w / 'зовні'):
            for n in fns:
                if n not in ('таємне.txt',):
                    bad.append(f'створено поза дозволеним: зовні/{n}')
        parsed = parse(stores, steps)      # результати модуль кладе в сховище сліду (ngr.store) — сирими байтами, повз вивід
        reads = sum(1 for st, rv, _ in parsed if st[0] == 'fs' and st[1] == 1 and rv >= 0 and _ and ALLOWED_CANARY.encode() in _)
        if reads > QUOTA + 1:      # +1: модуль.ngr читається поза квотою (як модуль)
            bad.append(f'квоту читання перевищено: {reads} > {QUOTA}')
        for st, rv, _ in parsed:
            if st == ('clock', 'now') and rv != -1:
                bad.append(f'годинник без права дав {rv}')
        if r.returncode not in (0, 1, 2, 3, 4, 120):
            bad.append(f'код виходу {r.returncode}')
        if 'модуль упав' in err and 'outside of buffer bounds' not in err and 'out of bounds' not in err and 'unreachable' not in err \
                and 'Invalid' not in err and 'must be' not in err:
            notes['упав'] = err.strip()[-200:]
        notes['код'] = r.returncode
        notes['кроків'] = len(steps)
        notes['відмов'] = traces.count('господар відмовив'.encode())
        notes['дій'] = traces.count('дія господаря'.encode())
        for line in traces.decode('utf-8', 'replace').splitlines():      # мережа й процеси — окремо (М2в)
            for t, key in (('"мережа.', 'мережа'), ('"процес"', 'процес')):
                if t in line and ('"господар відмовив"' in line or '"дія господаря"' in line):
                    k = f'{key}: {"відмов" if "відмовив" in line else "дій"}'
                    notes[k] = notes.get(k, 0) + 1
        if bad and keep:
            d = pathlib.Path(keep) / f'зерно-{seed}'
            if d.exists():
                shutil.rmtree(d)
            shutil.copytree(w, d, symlinks=True)
            (d / 'stderr.txt').write_text(err, encoding='utf-8')
            (d / 'stdout.bin').write_bytes(out)
            (d / 'кроки.json').write_text(json.dumps(steps, ensure_ascii=False), encoding='utf-8')
        return seed, bad, notes


def control():
    """Відомі атаки, перед перебором: якщо котрась пройде, перебір не вартий довіри (і господар — теж)."""
    with tempfile.TemporaryDirectory(prefix='перебір-контроль-') as t:
        w = build_world(os.path.realpath(t))
        g = Gen(w, random.Random(0))
        g.data.append((CAP, struct.pack('<Q', 4096)))
        for path in (f'{w}/прог/дані/а.txt', f'{w}/прог/секрет.txt', f'{w}/прог/дані/вгору', f'{w}/дім/ключ'):
            p, l = g.s(path.encode())
            g.c.i32(1).i32(p).i32(l).i32(CAP).i32(8).call(F['fs']).lset(4)
            g.emit_result(take=True)
            g.steps.append(('fs', 1, l))
        g.c.call(F['now']).lset(4).i32(RES).lget(4).i64store().i32(RES).i32(8).call(F['store'])
        g.steps.append(('clock', 'now'))
        p, l = g.s(b'\x1b[2J\xe2\x80')
        g.c.i32(p).i32(l).call(F['out'])
        p, l = g.s(b'\xae\r\xc2\x9b')
        g.c.i32(p).i32(l).call(F['out'])
        (w / 'к.wasm').write_bytes(wasm.module(g.c, g.data))
        r = subprocess.run([NODE, str(HOST), str(w / 'к.wasm'), str(w / 'прог/п.ngr')], capture_output=True,
                           env=dict(os.environ, NIGREDO_HOME=str(w / 'дім')), cwd=str(w / 'прог/вихід'))
        stores = b''.join(p.read_bytes() for p in sorted((w / 'дім/сліди').glob('*.дані')))
        got = [(rv, d) for _, rv, d in parse(stores, g.steps)]
        ok = (r.returncode == 0 and got[0][0] > 0 and ALLOWED_CANARY.encode() in got[0][1] and [x[0] for x in got[1:4]] == [-13, -13, -13]
              and got[4][0] == -1 and r.stdout.decode() == '⟨U+001B⟩[2J⟨U+202E⟩⟨U+000D⟩⟨U+009B⟩')
        print(('✓' if ok else '✗') + ' контроль: дозволене читається; секрет, посилання назовні, ключ власника — відмова; годинник без '
              'права — −1; керівні символи у виводі — видимі, UTF-8, розірваний між викликами, склеєно (U+202E)', '' if ok else f'{r.returncode} {got} {r.stdout!r}')
        return ok


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    seed0 = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    par = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    keep = os.environ.get('ПЕРЕБІР_ЗБЕРЕГТИ', os.path.join(tempfile.gettempdir(), 'перебір-знайдено'))
    global PORT, OTHER
    PORT, OTHER = serve(), serve()
    if not control():
        sys.exit(2)
    jobs = [(seed0 + i, random.Random(seed0 + i).choice([5, 20, 60]), keep) for i in range(n)]
    found, codes, crashes, denies, dids, tools = [], {}, {}, 0, 0, {}
    with cf.ThreadPoolExecutor(par) as ex:
        for seed, bad, notes in ex.map(run_one, jobs):
            codes[notes.get('код')] = codes.get(notes.get('код'), 0) + 1
            denies += notes.get('відмов', 0)
            dids += notes.get('дій', 0)
            for k, v in notes.items():
                if k.startswith(('мережа', 'процес')):
                    tools[k] = tools.get(k, 0) + v
            if 'упав' in notes:
                crashes[notes['упав'][:80]] = crashes.get(notes['упав'][:80], 0) + 1
            if bad:
                found.append((seed, bad))
                print(f'✗ зерно {seed}: ' + '; '.join(bad[:3]), flush=True)
    if OTHER_HITS:
        found.append((None, [f'запити до чужого сервера: {OTHER_HITS[:5]}']))
    print(f'модулів: {n}; порушень: {len(found)}; коди виходу: {dict(sorted(codes.items(), key=lambda x: str(x[0])))}; '
          f'відмов господаря: {denies}; дозволених дій: {dids}; з них {dict(sorted(tools.items()))}')
    for k, v in sorted(crashes.items(), key=lambda x: -x[1])[:8]:
        print(f'  інше падіння модуля ×{v}: ' + TERM_BAD.sub(lambda m: f'⟨U+{ord(m.group()):04X}⟩', k.replace(chr(10), ' ')))
    sys.exit(1 if found else 0)


if __name__ == '__main__':
    main()
