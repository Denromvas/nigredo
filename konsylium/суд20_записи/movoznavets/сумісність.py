import subprocess, os, sys, re
from concurrent.futures import ThreadPoolExecutor
D = os.path.dirname(os.path.abspath(__file__))
root = os.path.join(D, 'сумісність')
files = sorted(os.path.join(dp, f) for dp, _, fs in os.walk(root) for f in fs if f.endswith('.ngr'))
def run(tool, p):
    try:
        r = subprocess.run([os.path.join(D, '..', tool + '.sh'), os.path.basename(p)], cwd=os.path.dirname(p), capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
        return r.returncode, r.stdout, re.sub(r'1\.[78]', '1.X', r.stderr)
    except subprocess.TimeoutExpired:
        return 'таймаут', '', ''
def one(p):
    return p, run('ngr17', p), run('нгр18_еталон', p), run('ngr18', p)
diff = 0
with ThreadPoolExecutor(4) as ex:
    for p, a, b, c in ex.map(one, files):
        rel = os.path.relpath(p, root)
        if a != b or a[:2] != c[:2]:
            diff += 1
            print('≠', rel, '| 1.7:', a[0], a[2][-150:].replace('\n', ' '), '| 1.8 ет:', b[0], b[2][-150:].replace('\n', ' '), '| 1.8 Ат:', c[0], c[2][-150:].replace('\n', ' '))
print(f'програм: {len(files)}, розбіжностей: {diff}')
