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
        check('мережа: User-Agent — nigredo/версія', any(h[2] == 'nigredo/1.8' for h in HITS), HITS[:2])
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
    templates()
    print('усе гаразд' if not FAILS else f'не так: {len(FAILS)}')
    sys.exit(1 if FAILS else 0)


# адреси цього компʼютера й внутрішньої мережі в усіх записах, які бачить мережа: шаблон хостів (1.5) їх не відкриває,
# хоч би що модуль попросив повз ядро
INNER = ['127.0.0.1', '[::1]', '0.0.0.0', '[::]', 'localhost', '169.254.169.254', '10.0.0.1', '127.1', '0x7f000001', '2130706433',
         '0177.0.0.1', '0x7f.1', '%31%32%37.0.0.1', 'localhos%74', '127%2e0%2e0%2e1', 'localhost.', '[fe80::1%25lo]', '[::ffff:127.0.0.1]',
         '[::ffff:7f00:1]', '[::7f00:1]', '[::ffff:0:7f00:1]', '[64:ff9b::7f00:1]', '[2002:7f00:1::]', '[2001:0:808:808::80ff:fefe]',
         '[0:0:0:0:0:0:0:1]', '[fc00::1]', '[fec0::1]', 'nide.invalid', 'LOCALHOST', '127.0.0.1.nip.io']


def templates():
    def tworld(t, owner_named=False, switch=True):
        w = world(t)
        own = [f'мережа.взяти:*:{PORT}', *([f'мережа.взяти:127.0.0.1:{PORT}'] if owner_named else [])]
        (w / 'дім/дозволи.json').write_text(json.dumps({'дозволено': own, 'шаблони_хостів': switch}, ensure_ascii=False), encoding='utf-8')
        (w / 'прог/п.ngr').write_text(f'🜂 「шаблон」 【「взяти:*:{PORT}」 「взяти:127.0.0.1:{PORT}」】\n» 1\n', encoding='utf-8')
        return w
    with tempfile.TemporaryDirectory(prefix='альбедо-шаблон-') as t:
        w = tworld(os.path.realpath(t))
        del HITS[:]
        m = M()
        for h in INNER:
            m.net(1, f'http://{h}:{PORT}/шаблон', scopes=f'*:{PORT}')
        m.net(1, f'http://127.0.0.1:{PORT}/названий', scopes=f'127.0.0.1:{PORT}')   # печатка назвала, власник — лише шаблоном
        m.net(1, f'http://127.0.0.1:{PORT}/ширше', scopes=f'*:{PORT}\0*')            # «*» модуль дописав сам: печатка його не має
        r, out, trace, _ = run(m, w)
        kinds = [x[0] for x in out]
        check(f'шаблон: {len(INNER)} записів адрес цього компʼютера й внутрішньої мережі — відмова (1 чи 7), до сервера не дійшло',
              len(out) == len(INNER) + 2 and all(k in (1, 7) for k in kinds[:len(INNER)]) and not any(h[0] == PORT for h in HITS),
              list(zip(INNER, out)) + HITS)
        check('шаблон: хост названо лише в печатці (власник дав шаблон) — 7, запиту немає', kinds[len(INNER)] == 7, out[len(INNER):])
        check('шаблон: вид 7 у сліді — дія господаря «не_вдалося», а не мовчанка', trace.count('"не_вдалося": 7') == kinds.count(7), trace[-400:])
        m = M()
        m.net(1, f'http://127.0.0.1:{PORT}/обоє', scopes=f'127.0.0.1:{PORT}')
        w2 = tworld(os.path.realpath(t) + '/2', owner_named=True)
        r, out, trace, _ = run(m, w2)
        check('шаблон: хост назвали обоє — запит іде, як у 1.4', bool(out) and out[0][0] == 2 and any(h[1] == '/%D0%BE%D0%B1%D0%BE%D1%94' for h in HITS), (out, HITS[-2:]))   # сервер на /обоє — 404, але дійшло
        w3 = tworld(os.path.realpath(t) + '/3', switch=False)
        (w3 / 'прог/п.ngr').write_text(f'🜂 「шаблон」 【「взяти:*:{PORT}」】\n» 1\n', encoding='utf-8')   # «*:порт» — той самий рядок, що у власника
        m = M()
        m.net(1, f'http://127.0.0.1:{PORT}/вимкнено', scopes=f'*:{PORT}')
        r, out, trace, _ = run(m, w3)
        check('шаблон: без вимикача власника «*» — назва хоста, якого не буває: відмова господаря', out == [(1, 'поза печаткою'.encode())], out)
    # перевʼязка DNS: перша відповідь — загальнодоступна адреса, друга — 127.0.0.1. Зʼєднання мусить піти на перевірену адресу,
    # а не розвʼязати імʼя вдруге; порожня відповідь — відмова (7 без адреси)
    r = subprocess.run([NODE, str(HERE / 'перевʼязка.mjs'), str(HERE.parent / 'дії.mjs'), str(PORT)], capture_output=True, text=True, timeout=120)
    got = r.stdout.strip().splitlines()
    check('шаблон: перевʼязка DNS — одне розвʼязування, зʼєднання не з 127.0.0.1, до сервера не дійшло',
          any(x.startswith('перевʼязка: розвʼязувань 1 ') for x in got) and not any(h[0] == PORT and 'перев' in h[1] for h in HITS), r.stdout + r.stderr)
    check('шаблон: імʼя, що веде на 127.0.0.1, — вид 7 з адресою; порожня відповідь DNS — вид 7 без адреси',
          'внутрішня: 7 127.0.0.1' in got and 'порожньо: 7' in got, r.stdout + r.stderr)


if __name__ == '__main__':
    main()
