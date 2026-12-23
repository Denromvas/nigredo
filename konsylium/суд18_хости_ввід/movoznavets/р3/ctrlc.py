# pty: запустити команду, через T с надіслати Ctrl-C (\x03), чекати кінця; друкує екран і код
import os, pty, sys, time, select
T = float(sys.argv[1]); cmd = sys.argv[3:]
pid, fd = pty.fork()
if pid == 0: os.execvp(cmd[0], cmd)
out, t0, sent = b'', time.time(), False
while True:
    if not sent and time.time() - t0 >= T: os.write(fd, b'\x03'); sent = True
    r, _, _ = select.select([fd], [], [], 0.1)
    if r:
        try: d = os.read(fd, 65536)
        except OSError: break
        if not d: break
        out += d
    if time.time() - t0 > 60: os.kill(pid, 9); break
_, st = os.waitpid(pid, 0)
sys.stdout.write(out.decode('utf-8', 'replace')); print(f'\n[код {os.waitstatus_to_exitcode(st)}]')
