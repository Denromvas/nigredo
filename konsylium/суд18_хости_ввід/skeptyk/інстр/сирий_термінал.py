#!/usr/bin/env python3
"""Мій варіант термінал.py: кожен аргумент до «--» — сирі байти (Python-літерал bytes, напр. b'abc\\x04'), без
автоматичного Enter. Друкує, що бачив термінал (repr для керівних), і код."""
import os, pty, sys, time, select, signal, ast
a = sys.argv[1:]; k = a.index('--'); feeds = [ast.literal_eval(x) for x in a[:k]]; cmd = a[k+1:]
pid, fd = pty.fork()
if pid == 0:
    os.execvp(cmd[0], cmd)
out, t0, nxt = b'', time.time(), time.time() + 0.8
while True:
    if feeds and time.time() >= nxt:
        os.write(fd, feeds.pop(0)); nxt = time.time() + 0.6
    r, _, _ = select.select([fd], [], [], 0.1)
    if r:
        try: d = os.read(fd, 65536)
        except OSError: break
        if not d: break
        out += d
    if time.time() - t0 > 60:
        os.kill(pid, signal.SIGKILL); out += b'\n[understood: timeout]'; break
_, st = os.waitpid(pid, 0)
print(repr(out.decode('utf-8', 'backslashreplace'))[1:-1].replace('\\r\\n', '\n'))
print(f'[код {os.waitstatus_to_exitcode(st)}]')
