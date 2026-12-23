#!/usr/bin/env python3
"""python3 мій_термінал.py HEXБАЙТИ… -- КОМАНДА …  — кожен аргумент: байти у hex, пишуться як є (без доданого \n), пауза 0.8 с."""
import os, pty, sys, time, select, signal
a = sys.argv[1:]; k = a.index('--'); feed = [bytes.fromhex(x) for x in a[:k]]; cmd = a[k+1:]
pid, fd = pty.fork()
if pid == 0:
    import tty; tty.setraw(0); os.execvp(cmd[0], cmd)
out, t0, nxt = b'', time.time(), time.time() + 0.8
while True:
    if feed and time.time() >= nxt: os.write(fd, feed.pop(0)); nxt = time.time() + 0.8
    r, _, _ = select.select([fd], [], [], 0.1)
    if r:
        try: d = os.read(fd, 65536)
        except OSError: break
        if not d: break
        out += d
    if time.time() - t0 > 15: os.kill(pid, signal.SIGKILL); break
_, st = os.waitpid(pid, 0)
sys.stdout.write(out.decode('utf-8', 'replace')); print(f'\n[код {os.waitstatus_to_exitcode(st)}]')
