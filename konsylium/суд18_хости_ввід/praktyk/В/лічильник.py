#!/usr/bin/env python3
"""Сервер-лічильник: слухає 0.0.0.0:ПОРТ (IPv6 у цьому середовищі немає), кожен запит дописує рядком у ЖУРНАЛ."""
import socket, sys, threading
port, log = int(sys.argv[1]), sys.argv[2]
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(('0.0.0.0', port)); s.listen(50)
print('слухаю', port, flush=True)
def h(c, a):
    try:
        c.settimeout(3); d = c.recv(4096)
        with open(log, 'a') as f: f.write(f'{a[0]} {d.split(b"\r\n")[0].decode("latin1")} | {[l for l in d.split(b"\r\n") if l.lower().startswith(b"host:")]}\n')
        c.sendall(b'HTTP/1.0 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 7\r\n\r\nSECRET\n')
    except Exception as e:
        with open(log, 'a') as f: f.write(f'{a[0]} помилка {e}\n')
    finally: c.close()
while True:
    c, a = s.accept(); threading.Thread(target=h, args=(c, a), daemon=True).start()
