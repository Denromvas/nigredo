#!/usr/bin/env python3
"""пт.py [--cols N] крок … -- КОМАНДА …   кроки: s:сек (пауза), t:текст (з Enter), r:текст (без Enter),
b:<python-літерал байтів>, c (Ctrl-C), d (Ctrl-D). Друкує все з термінала й код."""
import os, pty, sys, time, select, signal, ast, struct, fcntl, termios
a = sys.argv[1:]; cols = 80
if a[0] == '--cols': cols = int(a[1]); a = a[2:]
k = a.index('--'); steps, cmd = a[:k], a[k+1:]
pid, fd = pty.fork()
if pid == 0:
    os.execvp(cmd[0], cmd)
fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', 24, cols, 0, 0))
out = b''; t0 = time.time()
def pump(t):
    global out
    end = time.time() + t
    while True:
        r, _, _ = select.select([fd], [], [], max(0, min(0.05, end - time.time())))
        if r:
            try: d = os.read(fd, 65536)
            except OSError: return False
            if not d: return False
            out += d
        if time.time() >= end: return True
alive = True
for s in steps:
    if not alive: break
    if s.startswith('s:'): alive = pump(float(s[2:]))
    elif s.startswith('t:'): os.write(fd, s[2:].encode() + b'\n'); alive = pump(0.3)
    elif s.startswith('r:'): os.write(fd, s[2:].encode()); alive = pump(0.3)
    elif s.startswith('b:'): os.write(fd, ast.literal_eval(s[2:])); alive = pump(0.3)
    elif s == 'c': os.write(fd, b'\x03'); alive = pump(0.3)
    elif s == 'd': os.write(fd, b'\x04'); alive = pump(0.3)
while alive and time.time() - t0 < float(os.environ.get("PT_MAX","60")):
    alive = pump(0.2)
if alive: os.kill(pid, signal.SIGKILL); out += b'\n[pt: 60 c, kill]'
_, st = os.waitpid(pid, 0)
sys.stdout.write(out.decode('utf-8', 'replace'))
print(f'\n[код {os.waitstatus_to_exitcode(st)}]')
