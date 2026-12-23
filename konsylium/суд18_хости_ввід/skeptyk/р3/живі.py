# Проба р3: запускає еталон у цьому ж процесі; через 1,5 с пише вміст nigredo.LIVE_GROUPS у файл (argv[1]).
import sys, threading, time
sys.path.insert(0, '/home/claude/суд18/заморожена3/interpreter')
import nigredo
out = sys.argv[1]
def dump():
    time.sleep(1.5)
    import os; os.write(2, ('\n[ГРУПИ ' + ' '.join(map(str, sorted(nigredo.LIVE_GROUPS))) + ']\n').encode())
threading.Thread(target=dump, daemon=True).start()
sys.argv = ['ngr'] + sys.argv[2:]
sys.exit(nigredo.entry())
