# обгортка: лише записує виклики os.killpg (і чи жива група) — інтерпретатор без змін; argv[1] — тека копії
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1] + '/interpreter')
real = os.killpg
def kp(g, s):
    try: os.killpg(g, 0) if False else real(g, 0); alive = 'жива'
    except ProcessLookupError: alive = 'немає'
    except PermissionError: alive = 'чужа'
    sys.stderr.write(f'[killpg({g}, {s}) — група {alive}]\n')
    return real(g, s) if alive == 'жива' else None
os.killpg = kp
import nigredo
sys.argv = ['ngr'] + sys.argv[2:]
sys.exit(nigredo.entry())
