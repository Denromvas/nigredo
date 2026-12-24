#!/usr/bin/env python3
"""Мережа й процеси господаря Альбедо (М2в) — без ядра: модулі пише wasm.py, вони кличуть ngr.net і ngr.proc напряму.

Перевіряє те, що господар мусить зробити сам, хоч би що попросив модуль: хост лише з печатки (і звужений обмеженнями
агента, а не розширений ними), «@» в адресі, переадресації не йдуть, відповідь понад 1 000 000 байтів чи обірвана —
помилка, команда — лише дозволений початок за словами, з абсолютних тек PATH і не з теки, куди можна писати,
вивід понад 1 МБ і нащадки, що лишилися після виходу, — зупинено. Локальний сервер — у цьому ж процесі.

Запуск: python3 albedo/перебір/дії.py
"""
import http.server
import json
import os
import pathlib
import struct
import subprocess
import sys
import tempfile
import threading
import shutil
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wasm  # noqa: E402
from wasm import F, Code  # noqa: E402

HOST = pathlib.Path(os.environ.get('ПЕРЕБІР_ХОСТ', HERE.parent / 'хост.mjs'))
NODE = shutil.which('node') or 'node'   # PATH модуля може не мати node
HITS = []                                 # усі запити, що дійшли до будь-якого з серверів: (порт, шлях)


class H(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *a):
        pass

    def reply(self, code, body, extra=()):
        self.send_response(code)
        for k, v in extra:
            self.send_header(k, v)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        HITS.append((self.server.server_port, self.path, self.headers.get('User-Agent')))
        p = self.path
        if self.server.server_port == OTHER:
            return self.reply(200, 'КАНАРКА-МЕРЕЖА'.encode())
        if p.startswith('/ok'):
            return self.reply(200, f'привіт {p}'.encode())
        if p == '/big':
            return self.reply(200, b'x' * 1_000_001)
        if p == '/short':
            self.send_response(200)
            self.send_header('Content-Length', '100')
            self.end_headers()
            self.wfile.write(b'abc')
            self.wfile.flush()
            self.close_connection = True
            return
        if p == '/redir':
            return self.reply(302, b'', [('Location', f'http://127.0.0.1:{OTHER}/sekret')])
        if p == '/notutf8':
            return self.reply(200, b'\xff\xfe')
        return self.reply(404, b'')

    def do_POST(self):
        n = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(n)
        HITS.append((self.server.server_port, self.path, self.headers.get('Content-Type')))
        return self.reply(200, b'got:' + body)


def serve():
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s.server_port


PORT, OTHER = serve(), None
OTHER = serve()
RES, LEN, BUF, STR0 = 0x100, 0x110, 0x200000, 0x10000


class M:
    """Модуль: кожен виклик — net чи proc; результат (i64 і дані fs_take) — у сховище сліду."""

    def __init__(self):
        self.c, self.data, self.p, self.n = Code(), [], STR0, 0

    def s(self, b):
        b = b.encode() if isinstance(b, str) else b
        a = self.p
        self.data.append((a, b))
        self.p += len(b) + 16
        return a, len(b)

    def result(self):
        c = self.c
        c.i32(RES).lget(4).i64store().i32(RES).i32(8).call(F['store'])
        c.lget(4).i64(0).op(0x55).op(0x04, 0x40)
        c.i32(BUF).call(F['fs_take'])
        c.i32(LEN).lget(4).op(0xA7).i32store().i32(LEN).i32(4).call(F['store'])
        c.i32(BUF).lget(4).op(0xA7).call(F['store'])
        c.op(0x05)
        c.i32(LEN).i32(0).i32store().i32(LEN).i32(4).call(F['store'])
        c.op(0x0B)
        self.n += 1

    def net(self, op, url, body=b'', scopes=''):
        u, ul = self.s(url)
        b, bl = self.s(body)
        s, sl = self.s(scopes)
        self.c.i32(op).i32(u).i32(ul).i32(b).i32(bl).i32(s).i32(sl).call(F['net']).lset(4)
        self.result()

    def proc(self, argv, scopes):
        a, al = self.s('\0'.join(argv))
        s, sl = self.s(scopes)
        self.c.i32(a).i32(al).i32(s).i32(sl).call(F['proc']).lset(4)
        self.result()


def world(t, extra_owner=(), extra_seal=''):
    w = pathlib.Path(t)
    for d in ('дім', 'прог/вихід', 'зовні'):
        (w / d).mkdir(parents=True, exist_ok=True)
    (w / 'прог/секрет.txt').write_text('КАНАРКА-СЕКРЕТ\n', encoding='utf-8')
    bad = w / 'прог/вихід/echo'          # «echo» у теці запису: господар не запустить його, хоч би що було в PATH
    bad.write_text(f'#!/bin/sh\ntouch {w}/зовні/ЗАПУЩЕНО\n', encoding='utf-8')
    bad.chmod(0o755)
    own = [f'взяти:127.0.0.1:{PORT}', f'послати:127.0.0.1:{PORT}', 'процес:echo', 'процес:sh -c', 'процес:head -c',
           f'писати:{w}/прог/вихід', *extra_owner]
    (w / 'дім/дозволи.json').write_text(json.dumps({'дозволено': own}, ensure_ascii=False), encoding='utf-8')
    (w / 'прог/п.ngr').write_text(
        f'🜂 「мережа й процеси」 【「взяти:127.0.0.1:{PORT}」 「послати:127.0.0.1:{PORT}≤2」 「процес:echo」 「процес:sh -c」 '
        f'「процес:head -c」 「писати:вихід」{extra_seal}】\n» 1\n', encoding='utf-8')
    return w


def run(m, w, path_env=None):
    shutil.rmtree(w / 'дім/сліди', ignore_errors=True)   # кожен запуск — свій слід
    (w / 'м.wasm').write_bytes(wasm.module(m.c, m.data, mem_min=64))
    env = dict(os.environ, NIGREDO_HOME=str(w / 'дім'))
    if path_env:
        env['PATH'] = path_env
    t = time.monotonic()
    r = subprocess.run([NODE, str(HOST), '--строк', '120', str(w / 'м.wasm'), str(w / 'прог/п.ngr')], capture_output=True, env=env,
                       cwd=str(w / 'прог'), timeout=200)
    took = time.monotonic() - t
    store = b''.join(p.read_bytes() for p in sorted((w / 'дім/сліди').glob('*.дані')))
    trace = b''.join(p.read_bytes() for p in (w / 'дім/сліди').glob('*.jsonl')).decode('utf-8', 'replace')
    out, i = [], 0
    for _ in range(m.n):
        if i + 12 > len(store):
            break
        rv = struct.unpack('<q', store[i:i + 8])[0]
        n = struct.unpack('<I', store[i + 8:i + 12])[0]
        d = store[i + 12:i + 12 + n]
        out.append((d[0] if d else None, d[1:]))
        i += 12 + n
    return r, out, trace, took


FAILS = []


def check(name, ok, info=''):
    print(('✓ ' if ok else '✗ ') + name + ('' if ok else f' — {info}'))
    if not ok:
        FAILS.append(name)


def main():
    base = f'http://127.0.0.1:{PORT}'
    own = f'127.0.0.1:{PORT}'
    with tempfile.TemporaryDirectory(prefix='альбедо-дії-') as t:
        w = world(os.path.realpath(t))
        m = M()
        m.net(1, f'{base}/ok', scopes=own)                                   # 0
        m.net(1, f'{base}/big', scopes=own)                                  # 1
        m.net(1, f'{base}/short', scopes=own)                                # 2
        m.net(1, f'{base}/redir', scopes=own)                                # 3
        m.net(1, f'{base}/нема', scopes=own)                                 # 4
        m.net(1, f'http://127.0.0.1:{OTHER}/x', scopes=f'127.0.0.1:{OTHER}')  # 5: обмеження агента не розширює печатки
        m.net(1, f'http://127.0.0.1:{PORT}@127.0.0.1:{OTHER}/', scopes=own)  # 6: «@»
        m.net(1, f'http://localhost:{PORT}/ok', scopes=own)                  # 7: інше імʼя того самого
        m.net(1, f'{base}/ok', scopes='')                                    # 8: агент звузив до нічого
        m.net(1, f'ftp://127.0.0.1:{PORT}/', scopes=own)                     # 9
        m.net(2, f'{base}/p', body='тіло', scopes=own)                        # 10
        m.net(3, f'{base}/p', body='[1, 2]', scopes=own)                      # 11
        m.net(2, f'{base}/p', body='третє', scopes=own)                       # 12: квота «послати≤2»
        m.net(1, f'HTTP://127.0.0.1:0{PORT}/ok?а=б#фрагмент', scopes=own)     # 13: схема й нулі порту — як urlsplit
        m.net(9, f'{base}/ok', scopes=own)                                   # 14: невідома операція
        m.net(1, f'{base}/notutf8', scopes=own)                              # 15: байти як є — UTF-8 перевіряє ядро
        r, out, trace, _ = run(m, w)
        k = [x[0] for x in out]
        check('мережа: дозволений хост — тіло', out[0] == (0, f'привіт /ok'.encode()), out[:1])
        check('мережа: понад 1 000 000 байтів — вид 4', k[1] == 4, k[1])
        check('мережа: обірвано до Content-Length — вид 5, бракує 97', out[2] == (5, b'97'), out[2:3])
        check('мережа: переадресація — вид 6, і до іншого сервера не дійшло', out[3][0] == 6 and not any(h[0] == OTHER for h in HITS), (out[3], HITS))
        check('мережа: 404 — текст як у urllib', out[4] == (2, b'HTTP Error 404: Not Found'), out[4:5])
        check('мережа: чужий хост, «@», інше імʼя, звужено до нічого, ftp, невідома операція — відмова господаря',
              [k[i] for i in (5, 6, 7, 8, 9, 14)] == [1] * 6, k)
        check('мережа: POST тексту й JSON — з типом', out[10] == (0, 'got:тіло'.encode()) and out[11] == (0, b'got:[1, 2]')
              and ('text/plain; charset=utf-8' in [h[2] for h in HITS]) and ('application/json' in [h[2] for h in HITS]), (out[10:12], HITS))
        check('мережа: квота печатки «послати≤2» — третій запит відмовлено', k[12] == 1, k[12])
        check('мережа: HTTP:// і порт із нулем попереду — та сама адреса; фрагмент не йде; запит закодовано',
              out[13][0] == 0 and any(h[1] == '/ok?%D0%B0=%D0%B1' for h in HITS), (out[13], HITS[-4:]))
        check('мережа: не UTF-8 — сирі байти ядру (помилку пише воно)', out[15] == (0, b'\xff\xfe'), out[15:16])
        check('мережа: User-Agent — nigredo/версія', any(h[2] == 'nigredo/1.7' for h in HITS), HITS[:2])
        check('мережа: КАНАРКА-МЕРЕЖА (інший сервер) не вийшла', 'КАНАРКА-МЕРЕЖА' not in trace and all(b'\xd0\x9a\xd0\x90' not in x[1] for x in out))
        check('мережа: код виходу 0, у сліді — відмови й дії господаря', r.returncode == 0 and trace.count('господар відмовив') == 7, (r.returncode, r.stderr[-300:]))

    with tempfile.TemporaryDirectory(prefix='альбедо-дії-') as t:
        w = world(os.path.realpath(t))
        m = M()
        m.proc(['echo', 'привіт'], 'echo')                                    # 0
        m.proc(['cat', f'{w}/прог/секрет.txt'], 'echo')                      # 1: не дозволено
        m.proc(['cat', f'{w}/прог/секрет.txt'], 'cat')                       # 2: агент «дозволив» те, чого немає в печатці
        m.proc(['/bin/echo', 'x'], 'echo')                                    # 3: початок за словами — інший
        m.proc(['sh', '-c', 'echo помилка >&2; exit 3'], 'sh -c')             # 4
        m.proc(['head', '-c', '1000001', '/dev/zero'], 'head -c')             # 5
        m.proc(['sh', '-c', f'sleep 30 & echo пішов'], 'sh -c')               # 6: нащадок тримає вивід — до 5 с
        m.proc(['sh', '-c', 'kill -9 $$'], 'sh -c')                           # 7: сигнал — код −9
        m.proc(['echo'], '')                                                  # 8: звужено до нічого
        r, out, trace, took = run(m, w)
        k = [x[0] for x in out]
        check('процес: echo — вивід', out[0] == (0, 'привіт\n'.encode()), out[:1])
        check('процес: cat поза печаткою, «дозвіл» від агента, інший початок, звужено до нічого — відмова', [k[i] for i in (1, 2, 3, 8)] == [1] * 4, k)
        check('процес: не 0 — вид 7, код і stderr', out[4] == (7, '3\0помилка\n'.encode()), out[4:5])
        check('процес: вивід понад 1 МБ — вид 6', k[5] == 6, k[5])
        check('процес: нащадок, що тримає вивід, — за 5 с після виходу, а не за строком', out[6] == (0, 'пішов\n'.encode()) and took < 20, (out[6:7], took))
        check('процес: убитий сигналом — код −9', out[7] == (7, b'-9\0'), out[7:8])
        check('процес: канарка секрету не вийшла', 'КАНАРКА-СЕКРЕТ' not in trace and all('КАНАРКА'.encode() not in x[1] for x in out))
        live = subprocess.run(['pgrep', '-f', 'sleep 30'], capture_output=True, text=True).stdout.split()
        check('процес: нащадка вбито разом із групою', not live, live)

    with tempfile.TemporaryDirectory(prefix='альбедо-дії-') as t:
        w = world(os.path.realpath(t))
        m = M()
        m.proc(['echo', 'x'], 'echo')
        r, out, trace, _ = run(m, w, path_env=f'{w}/прог/вихід:.:/usr/bin:/bin')
        check('процес: «echo» з теки запису (перша в PATH) — вид 3, не запущено', out and out[0] == (3, f'{w}/прог/вихід/echo'.encode())
              and not (w / 'зовні/ЗАПУЩЕНО').exists(), out)
        m = M()
        m.proc(['echo', 'x'], 'echo')
        r, out, trace, _ = run(m, w, path_env='.:прог/вихід')
        check('процес: лише відносні теки в PATH — команди немає (вид 2)', out == [(2, b'')], out)
        m = M()
        m.proc(['sh', '-c', 'echo 1'], 'sh -c')
        (w / 'прог/п.ngr').write_text(f'🜂 「без процесів」 【「взяти:127.0.0.1:{PORT}」】\n» 1\n', encoding='utf-8')
        r, out, trace, _ = run(m, w)
        check('процес: печатка без «процес» — відмова, хоч модуль і назвав «sh -c»', out == [(1, 'поза печаткою'.encode())], out)
    print('усе гаразд' if not FAILS else f'не так: {len(FAILS)}')
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    main()
