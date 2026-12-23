#!/usr/bin/env python3
"""тр.py 'літерал' … -- КОМАНДА: кожен аргумент — Python-літерал (str → UTF-8, або bytes), без додавання \\n, пауза PAUSE (0.8 с).
Друкує, що бачив термінал (останні TAIL символів), і код. CAP — межа часу."""
import os, pty, sys, time, select, ast
a = sys.argv[1:]; k = a.index('--'); cmd = a[k + 1:]
feed = [(lambda v: v.encode() if isinstance(v, str) else v)(ast.literal_eval(x)) for x in a[:k]]
pid, fd = pty.fork()
if pid == 0: os.execvp(cmd[0], cmd)
P = float(os.environ.get('PAUSE', '0.8'))
out, t0, nxt = b'', time.time(), time.time() + P
while True:
    if feed and time.time() >= nxt: os.write(fd, feed.pop(0)); nxt = time.time() + P
    r, _, _ = select.select([fd], [], [], 0.1)
    if r:
        try: d = os.read(fd, 65536)
        except OSError: break
        if not d: break
        out += d
    if time.time() - t0 > float(os.environ.get("CAP", "60")): os.kill(pid, 9); out += b'\n[CAP: kill]'; break
_, st = os.waitpid(pid, 0)
s = out.decode('utf-8', 'replace'); T = int(os.environ.get('TAIL', '600'))
print(s[-T:].replace('x'*40, '[x40]')); print(f'[код {os.waitstatus_to_exitcode(st)}]')
