"""Запускати лише в окремому просторі pid: timeout 60 unshare -pf --mount-proc python3 -B р3/жертва.py
Програма: 🜔python (міст виходить), потім 🜔ввід. Поки чекає вводу, сторонній процес (група-лідер) отримує pid мосту.
Потім Ctrl-C. Чи вбито сторонній процес?"""
import os, pty, sys, time, select, subprocess
here = os.path.dirname(os.path.abspath(__file__))
log = os.path.join(here, 'pids.txt')
open(log, 'w').close()
mode = sys.argv[1] if len(sys.argv) > 1 else 'python'
prog = {'python': 'мв', 'процес': 'мп', 'контроль': 'мв'}[mode]
env = dict(os.environ, NIGREDO_HOME=os.path.join(here, prog))
pid, fd = pty.fork()
if pid == 0:
    os.execvpe('python3', ['python3', '-B', os.path.join(here, 'стара_група2.py'), log, '--', os.path.join(here, prog + '.ngr')], env)
out = b''; t0 = time.time()
while b'\xd0\xb2\xd0\xb2\xd1\x96\xd0\xb4 \xe2\x80\xba' not in out and time.time() - t0 < 20:   # «ввід ›»
    r, _, _ = select.select([fd], [], [], 0.1)
    if r: out += os.read(fd, 65536)
stale = int(open(log).read().split()[0])
print('pid мосту (уже вийшов):', stale, '| живий?', os.path.exists(f'/proc/{stale}'))
if mode != 'контроль':
    with open('/proc/sys/kernel/ns_last_pid', 'w') as f: f.write(str(stale - 1))   # лише в цьому просторі pid
victim = subprocess.Popen(['sleep', '60'], start_new_session=True)
print('сторонній процес: pid', victim.pid, 'група', os.getpgid(victim.pid))
os.write(fd, b'\x03'); time.sleep(2)
print('після Ctrl-C сторонній процес:', 'ЖИВИЙ' if victim.poll() is None else f'ВБИТО (код {victim.returncode})')
_, st = os.waitpid(pid, 0); print('ngr: код', os.waitstatus_to_exitcode(st))
if victim.poll() is None: victim.kill()
