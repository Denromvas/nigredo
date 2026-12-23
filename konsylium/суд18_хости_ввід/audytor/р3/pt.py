#!/usr/bin/env python3
"""pt.py [--cols N] ДІЯ… -- КОМАНДА…   дії: t:ТЕКСТ (без Enter), n (Enter), c (Ctrl-C), d (Ctrl-D),
s:СЕК (пауза), r:N:СИМВОЛ (N разів символ без Enter), w (чекати 1 с). Друкує все з термінала й код. 60 с — межа."""
import os, pty, sys, time, select, signal, fcntl, termios, struct
a = sys.argv[1:]; cols = 80
if a[0] == '--cols': cols = int(a[1]); a = a[2:]
k = a.index('--'); acts, cmd = a[:k], a[k+1:]
pid, fd = pty.fork()
if pid == 0:
    os.execvp(cmd[0], cmd)
fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', 24, cols, 0, 0))
out = b''; t0 = time.time()
def pump(t):
    global out
    end = time.time() + t
    while time.time() < end:
        r, _, _ = select.select([fd], [], [], 0.05)
        if r:
            try: d = os.read(fd, 65536)
            except OSError: return False
            if not d: return False
            out += d
    return True
pump(0.8)
for x in acts:
    if x.startswith('t:'): os.write(fd, x[2:].encode())
    elif x == 'n': os.write(fd, b'\n')
    elif x == 'c': os.write(fd, b'\x03')
    elif x == 'd': os.write(fd, b'\x04')
    elif x.startswith('s:'): pump(float(x[2:])); continue
    elif x.startswith('r:'):
        _, n, ch = x.split(':', 2); data = (ch * int(n)).encode()
        for i in range(0, len(data), 512):
            os.write(fd, data[i:i+512]); pump(0.02)
    elif x == 'w': pump(1); continue
    pump(0.6)
while pump(0.5):
    if time.time() - t0 > 60:
        os.kill(pid, signal.SIGKILL); out += b'\n[pt: 60 s]'; break
_, st = os.waitpid(pid, 0)
sys.stdout.write(out.decode('utf-8', 'replace'))
print(f'\n[код {os.waitstatus_to_exitcode(st)}]')
