#!/usr/bin/env python3
"""Сумісність: кожна програма корпусу — норма 1.6 (еталон) проти чернетки 1.7 (еталон і Атанор): код, stdout, stderr."""
import concurrent.futures as cf
import json
import os
import pathlib
import subprocess
import sys

S = pathlib.Path('/home/claude/суд19/суд')
RUN = {'16': [str(S / 'ngr16.sh')], '17е': [str(S / 'нгр17_еталон.sh')], '17а': [str(S / 'ngr17.sh')]}
root = pathlib.Path(sys.argv[1])
out = pathlib.Path(sys.argv[2])
which = sys.argv[3].split(',') if len(sys.argv) > 3 else ['16', '17е']
env = dict(os.environ, NIGREDO_HOME=str(S / 'orkestrator' / 'home_сум'))
env.pop('NIGREDO_PY', None)


def one(p):
    r = {}
    for k in which:
        try:
            c = subprocess.run(RUN[k] + [p.name], cwd=p.parent, capture_output=True, timeout=20, env=env,
                               stdin=subprocess.DEVNULL)
            r[k] = [c.returncode, c.stdout.decode('utf-8', 'replace'), c.stderr.decode('utf-8', 'replace')]
        except subprocess.TimeoutExpired:
            r[k] = ['timeout', '', '']
    return str(p), r


files = sorted(root.rglob('*.ngr'))
diff = []
n = 0
with cf.ThreadPoolExecutor(3) as ex:
    for p, r in ex.map(one, files):
        n += 1
        base = r[which[0]]
        for k in which[1:]:
            if r[k] != base:
                diff.append({'файл': p, 'з': which[0], 'проти': k, which[0]: base, k: r[k]})
out.write_text(json.dumps({'програм': n, 'розбіжностей': len(diff), 'розбіжності': diff}, ensure_ascii=False, indent=1),
               encoding='utf-8')
print(n, len(diff))
