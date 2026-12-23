# python3 pty_w.py ШИРИНА КРОК… -- команда (як р2/pty_seq.py, але з розміром термінала; сирий вивід у вихід.bin)
import os, pty, sys, time, select
# python3 pty_seq.py КРОК… -- команда; КРОК: t:текст (без Enter), n (Enter), d (Ctrl-D), c (Ctrl-C), s:сек (пауза), x:hex
import fcntl, termios, struct
W = int(sys.argv[1]); k = sys.argv.index('--'); steps, cmd = sys.argv[2:k], sys.argv[k + 1:]
pid, fd = pty.fork()
if pid == 0:
    fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack('HHHH', 24, W, 0, 0))
    os.execvp(cmd[0], cmd)
out = b''
def drain(t):
    global out
    t0 = time.time()
    while time.time() - t0 < t:
        r, _, _ = select.select([fd], [], [], 0.05)
        if r:
            try: d = os.read(fd, 65536)
            except OSError: return True
            if not d: return True
            out += d
    return False
drain(0.8); dead = False
for s in steps:
    if dead: break
    if s.startswith('t:'): os.write(fd, s[2:].encode())
    elif s.startswith('x:'): os.write(fd, bytes.fromhex(s[2:]))
    elif s == 'n': os.write(fd, b'\n')
    elif s == 'd': os.write(fd, b'\x04')
    elif s == 'c': os.write(fd, b'\x03')
    elif s.startswith('s:'): dead = drain(float(s[2:])); continue
    dead = drain(0.4)
if not dead: drain(4)
try:
    _, st = os.waitpid(pid, os.WNOHANG)
    if _ == 0:
        os.kill(pid, 9); _, st = os.waitpid(pid, 0); print('[ще живий — зупинено мною]')
except ChildProcessError: st = 0
open('вихід.bin','wb').write(out); print(out.decode('utf-8', 'replace'))
print('[код', os.waitstatus_to_exitcode(st), ']')
