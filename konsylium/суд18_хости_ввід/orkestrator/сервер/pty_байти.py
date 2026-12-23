import os, pty, sys, time, select
# python3 pty_байти.py HEXРЯДОК -- команда … : набрати сирі байти (hex) і Enter
data = bytes.fromhex(sys.argv[1]); cmd = sys.argv[3:]
pid, fd = pty.fork()
if pid == 0: os.execvp(cmd[0], cmd)
time.sleep(0.8); os.write(fd, data + b'\n'); out = b''
t0 = time.time()
while time.time() - t0 < 30:
    r, _, _ = select.select([fd], [], [], 0.2)
    if r:
        try: d = os.read(fd, 65536)
        except OSError: break
        if not d: break
        out += d
_, st = os.waitpid(pid, 0); print(repr(out.decode('utf-8', 'replace'))); print('код', os.waitstatus_to_exitcode(st))
