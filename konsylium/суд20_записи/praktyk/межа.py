#!/usr/bin/env python3
"""Найменше N прапорця (--кроки / --розмір), за якого програма проходить (код 0). межа.py ПРАПОРЕЦЬ ВИКОНАВЕЦЬ ПРОГ…"""
import subprocess, sys, os
D = os.path.dirname(os.path.abspath(__file__))
EX = {'A': '../ngr18.sh', 'E': '../нгр18_еталон.sh', 'AL': '../альбедо18.sh'}
flag, ex, progs = sys.argv[1], sys.argv[2], sys.argv[3:]
def ok(p, n):
    env = dict(os.environ)
    if ex == 'AL': env['NIGREDO_HOME'] = os.path.join(D, 'дім_альбедо')
    r = subprocess.run([EX[ex], flag, str(n), p], cwd=D, capture_output=True, text=True, env=env)
    return r.returncode == 0, r
for p in progs:
    lo, hi = 0, 1
    while not ok(p, hi)[0]:
        hi *= 2
        if hi > 10**7: break
    while lo + 1 < hi:
        m = (lo + hi) // 2
        if ok(p, m)[0]: hi = m
        else: lo = m
    print(p, ex, flag, 'межа', hi, '| нижче:', ok(p, hi - 1)[1].stderr.strip()[-150:])
