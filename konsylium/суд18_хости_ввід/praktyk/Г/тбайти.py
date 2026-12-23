#!/usr/bin/env python3
"""Як ../../термінал.py, але рядки задано як Python-літерали байтів (b'\\xff'), без додавання \\n — для не UTF-8 і керівних."""
import os, pty, sys, time, select, ast
a = sys.argv[1:]; k = a.index('--'); feed, cmd = [ast.literal_eval(x) for x in a[:k]], a[k + 1:]
pid, fd = pty.fork()
if pid == 0: os.execvp(cmd[0], cmd)
out, t0, nxt = b'', time.time(), time.time() + 0.8
while True:
    if feed and time.time() >= nxt: os.write(fd, feed.pop(0)); nxt = time.time() + 0.8
    r, _, _ = select.select([fd], [], [], 0.1)
    if r:
        try: d = os.read(fd, 65536)
        except OSError: break
        if not d: break
        out += d
    if time.time() - t0 > float(os.environ.get("CAP", "60")): os.kill(pid, 9); break
_, st = os.waitpid(pid, 0)
print(repr(out)); print(f'[код {os.waitstatus_to_exitcode(st)}]')
