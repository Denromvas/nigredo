# як ../термінал.py, але рядки — байти в Python-нотації (eval), напр. "b'\\xff\\n'"; без автоматичного \n
import os, pty, sys, time, select
a = sys.argv[1:]; k = a.index('--'); feed = [eval(x) for x in a[:k]]; cmd = a[k+1:]
pid, fd = pty.fork()
if pid == 0: os.execvp(cmd[0], cmd)
out, nxt, t0 = b'', time.time() + 0.8, time.time()
while True:
    if feed and time.time() >= nxt:
        os.write(fd, feed.pop(0)); nxt = time.time() + 0.8
    r, _, _ = select.select([fd], [], [], 0.1)
    if r:
        try: d = os.read(fd, 65536)
        except OSError: break
        if not d: break
        out += d
    if time.time() - t0 > 60: os.kill(pid, 9); break
_, st = os.waitpid(pid, 0)
sys.stdout.write(out.decode('utf-8', 'replace')); print(f'\n[код {os.waitstatus_to_exitcode(st)}]')
