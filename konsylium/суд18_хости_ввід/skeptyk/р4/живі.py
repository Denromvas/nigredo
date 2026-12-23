# Проба р4: як р3, але на заморожена5; ще записує pid кожного запущеного процесу (міст 🜔python), щоб жертва взяла
# саме його pid навіть тоді, коли LIVE_GROUPS уже порожній.
import sys, threading, time, subprocess
sys.path.insert(0, '/home/claude/суд18/заморожена5/interpreter')
import nigredo
PIDS = []
_P = subprocess.Popen
class P(_P):
    def __init__(self, *a, **k):
        super().__init__(*a, **k); PIDS.append(self.pid)
subprocess.Popen = P
def dump():
    time.sleep(1.5)
    import os; os.write(2, ('\n[ГРУПИ ' + ' '.join(map(str, sorted(nigredo.LIVE_GROUPS))) + '][МОСТИ ' + ' '.join(map(str, PIDS)) + ']\n').encode())
threading.Thread(target=dump, daemon=True).start()
sys.argv = ['ngr'] + sys.argv[2:]
sys.exit(nigredo.entry())
