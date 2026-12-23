import os, pty, sys, time, select
# python3 pty_ctrlc.py ЗАТРИМКА РЯДОК -- команда: набрати Ctrl-C, почекати, набрати РЯДОК і Enter
delay, line, cmd = float(sys.argv[1]), sys.argv[2], sys.argv[4:]
pid, fd = pty.fork()
if pid == 0: os.execvp(cmd[0], cmd)
def drain(t):
    out = b''; t0 = time.time()
    while time.time() - t0 < t:
        r, _, _ = select.select([fd], [], [], 0.1)
        if r:
            try: d = os.read(fd, 65536)
            except OSError: return out, True
            if not d: return out, True
            out += d
    return out, False
o1, _ = drain(1.0); os.write(fd, b'\x03'); o2, dead = drain(delay)
o3 = b''
if not dead:
    os.write(fd, line.encode() + b'\n'); o3, _ = drain(5)
_, st = os.waitpid(pid, 0)
for n, o in (('до ^C', o1), ('після ^C', o2), ('після рядка', o3)):
    print(n, ':', repr(o.decode('utf-8', 'replace')[-300:]))
print('код', os.waitstatus_to_exitcode(st), '| процес завершився до рядка' if dead else '| процес жив після ^C')
