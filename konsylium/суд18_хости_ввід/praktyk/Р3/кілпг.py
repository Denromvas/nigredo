import os, sys
FZ = os.environ.get('FZ', '/home/claude/суд18/заморожена4')
real = os.killpg
def lg(pg, sig):
    try: os.kill(pg, 0); st = 'жива'
    except ProcessLookupError: st = 'немає'
    except PermissionError: st = 'чужа'
    sys.stderr.write(f'[killpg({pg},{sig}) — група {st}]\n')
    return real(pg, sig)
os.killpg = lg
sys.path.insert(0, FZ + '/interpreter')
import nigredo
sys.exit(nigredo.entry())
