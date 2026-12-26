#!/usr/bin/env python3
import subprocess, sys, os, pathlib
D = pathlib.Path(__file__).resolve().parent
ENV = dict(os.environ, NIGREDO_HOME=os.environ.get('NIGREDO_HOME', str(D / 'дім2')))
T = {'е18': str(D.parent / 'нгр18_еталон.sh'), 'ат18': str(D.parent / 'ngr18.sh'), 'алб': str(D.parent / 'альбедо18.sh')}
flag, progs = sys.argv[1], sys.argv[2:]
def ok(w, p, n):
    r = subprocess.run([T[w], flag, str(n), p], capture_output=True, text=True, env=ENV)
    return r.returncode == 0, r.stderr.strip()[-160:]
for p in progs:
    for w in T:
        lo, hi = 1, 10**7
        while lo < hi:
            m = (lo + hi) // 2
            if ok(w, p, m)[0]: hi = m
            else: lo = m + 1
        print(p, w, flag, 'мінімум', lo, '| на', lo - 1, ':', ok(w, p, lo - 1)[1])
