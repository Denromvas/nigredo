#!/usr/bin/env python3
"""python3 ../термінал.py [--пауза С] [--eof] 'рядок1' 'рядок2' … -- КОМАНДА …
Запускає команду в справжньому терміналі (pty), набирає кожен рядок з Enter (після паузи), з --eof наприкінці — Ctrl-D,
друкує все, що бачив термінал (stdout і stderr разом, як людина), і код виходу. 120 с — межа."""
import os, pty, sys, time, select, signal
a = sys.argv[1:]
pause, eof = 0.8, False
while a and a[0].startswith('--') and a[0] != '--':
    if a[0] == '--пауза': pause = float(a[1]); a = a[2:]
    elif a[0] == '--eof': eof = True; a = a[1:]
    else: sys.exit('невідомий прапорець ' + a[0])
k = a.index('--'); lines, cmd = a[:k], a[k + 1:]
pid, fd = pty.fork()
if pid == 0:
    os.execvp(cmd[0], cmd)
out, t0, feed = b'', time.time(), list(lines)
nxt = time.time() + pause
while True:
    if feed and time.time() >= nxt:
        os.write(fd, feed.pop(0).encode() + b'\n'); nxt = time.time() + pause
    elif not feed and eof:
        time.sleep(pause); os.write(fd, b'\x04'); eof = False
    r, _, _ = select.select([fd], [], [], 0.1)
    if r:
        try: d = os.read(fd, 65536)
        except OSError: break
        if not d: break
        out += d
    if time.time() - t0 > 120:
        os.kill(pid, signal.SIGKILL); out += '\n[термінал: понад 120 с, зупинено]'.encode(); break
_, st = os.waitpid(pid, 0)
sys.stdout.write(out.decode('utf-8', 'replace'))
print(f'\n[код {os.waitstatus_to_exitcode(st)}]')
