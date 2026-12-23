# лише записує виклики os.killpg (чи група ще жива) і запускає замороженого ngr
import os, sys, runpy
I = '/home/claude/суд18/заморожена4/interpreter'
sys.path.insert(0, I)
orig = os.killpg
def kp(g, s):
    try:
        orig(g, 0); st = 'жива'
    except ProcessLookupError:
        st = 'немає'
    except PermissionError:
        st = 'чужа'
    os.write(2, f'[killpg({g}, {s}) — група {st}]\n'.encode())
    return orig(g, s)
os.killpg = kp
sys.argv = [I + '/ngr.py'] + sys.argv[1:]
runpy.run_path(I + '/ngr.py', run_name='__main__')
