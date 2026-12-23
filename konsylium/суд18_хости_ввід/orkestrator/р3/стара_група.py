"""Обгортка: еталон заморожена3, але os.killpg пише в stderr, кого й чи жива група до сигналу. python3 -B стара_група.py -- аргументи ngr…"""
import sys, os
sys.path.insert(0, '/home/claude/суд18/заморожена3/interpreter')
real = os.killpg
def logged(g, sig):
    try:
        real(g, 0); alive = 'жива'
    except OSError:
        alive = 'немає'
    sys.stderr.write(f'[killpg({g}, {sig}) — група {alive}]\n'); sys.stderr.flush()
    return real(g, sig)
os.killpg = logged
import nigredo
sys.argv = ['ngr'] + sys.argv[2:]
sys.exit(nigredo.entry())
