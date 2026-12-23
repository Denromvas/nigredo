"""Обгортка еталона заморожена5: лише записує pid кожного Popen у файл (argv[1]) — більше нічого не змінює."""
import sys, os, subprocess
sys.path.insert(0, '/home/claude/суд18/заморожена5/interpreter')
log = sys.argv[1]
logf = open(log, 'a', buffering=1)   # відкрито до замка ОС
R = subprocess.Popen
class P(R):
    def __init__(s, *a, **k):
        super().__init__(*a, **k)
        logf.write(f'{s.pid}\n')
subprocess.Popen = P
import nigredo
sys.argv = ['ngr'] + sys.argv[3:]
sys.exit(nigredo.entry())
