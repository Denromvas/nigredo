# Проба р3: pty-драйвер. Запускає живі.py з програмою під терміналом; читає групу 🜔python, що вже завершився;
# форками доводить, щоб той самий pid отримав новий лідер сеансу (моя жертва: sleep 301.7, setsid); тоді Ctrl-C програмі.
import os, pty, sys, time, select, signal
gl = os.path.abspath('групи.txt')
if os.path.exists(gl): os.remove(gl)
pid, fd = pty.fork()
if pid == 0:
    os.execvp('python3', ['python3', '-I', '-B', 'живі.py', gl] + sys.argv[1:])
out = b''
def drain(t):
    global out
    end = time.time() + t
    while time.time() < end:
        r, _, _ = select.select([fd], [], [], 0.05)
        if r:
            try: d = os.read(fd, 65536)
            except OSError: return
            if not d: return
            out += d
drain(2.5)
import re; m = re.search(r'\[ГРУПИ ([0-9 ]*)\]\[МОСТИ ([0-9 ]*)\]'.encode(), out)
groups, bridges = m.group(1).decode().split(), m.group(2).decode().split()
print('LIVE_GROUPS після завершення 🜔python:', groups, '; pid мостів:', bridges)
target = int(bridges[0])
print('чи живий процес', target, ':', os.path.exists(f'/proc/{target}'))
victim = None
t0 = time.time()
while time.time() - t0 < 120 and victim is None:
    c = os.fork()
    if c == 0:
        if os.getpid() == target:
            os.setsid(); os.execvp('sleep', ['sleep', '301.7'])
        os._exit(0)
    if c == target:
        victim = c
    else:
        os.waitpid(c, 0)
    drain(0)
print('жертва (мій sleep 301.7, лідер групи):', victim, f'за {time.time()-t0:.1f} с')
if victim:
    os.write(fd, b'\x03')
    drain(2)
    try:
        r = os.waitpid(victim, os.WNOHANG)
        print('стан жертви після Ctrl-C програмі:', 'вбита сигналом %d' % os.WTERMSIG(r[1]) if r[0] and os.WIFSIGNALED(r[1]) else 'жива' if r[0]==0 else r)
    finally:
        try: os.kill(victim, signal.SIGKILL); os.waitpid(victim, 0)
        except OSError: pass
else:
    os.write(fd, b'\x03'); drain(2)
_, st = os.waitpid(pid, 0)
print(out.decode('utf-8', 'replace').replace('\r\n', '\n'))
print('[код програми]', os.waitstatus_to_exitcode(st))
