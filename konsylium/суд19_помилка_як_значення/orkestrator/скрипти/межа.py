# межа.py — обрізання словника ξ на межі --розмір: для кожної програми й межі — код, обрізано, ρ текст, значення
import subprocess, sys, os, json
O = '/home/claude/суд19/суд/orkestrator'
env = dict(os.environ, NIGREDO_HOME=O + '/home3', TMPDIR=O + '/tmp', PYTHONDONTWRITEBYTECODE='1')
EX = {'е': ['python3', '-B', '/home/claude/суд19/заморожена5/interpreter/ngr.py'], 'а': ['/home/claude/суд19/athanor19']}
a300 = 'a' * 300
emo = '👩‍👩‍👧' * 40
P = {
 'лог': f'← р ξ ☠ 『「код」 42 「лог」 「{a300}」』',
 'діл': '← р ξ ÷ 1 ν 「0」',
 'текст': f'← р ξ ☠ 「{a300}」',
 'емодзі': f'← р ξ ☠ 「{emo}」',
 'суб': f'← р ξ 🜁 「п」 「н」 【】 ☠ 「{a300}」',
 'цикл': f'← р ξ μ 【1 2 3】 λi ¿ ＝ i 3 ☠ 「{a300}」 i',
}
tail = '\n» 【§ р 「обрізано」 ρ § р 「текст」 § р 「значення」 § р 「цикл」】\n» ☂ ' 
sizes = list(range(30, 130)) + list(range(130, 760, 9))
which = sys.argv[1:] or ['е']
res = {}
for w in which:
    for name, body in P.items():
        rows = []
        for s in (sizes if w == 'е' else sizes[::5]):
            prog = '🜂\n' + body + '\n» 【§ р 「обрізано」 ρ § р 「текст」 § р 「значення」 § р 「цикл」】\n'
            r = subprocess.run(EX[w] + ['--розмір', str(s), '-e', prog], capture_output=True, text=True, env=env, timeout=60)
            rows.append([s, r.returncode, r.stdout.strip(), r.stderr.strip()[-90:]])
        res[f'{w}/{name}'] = rows
json.dump(res, open(O + '/п3/межа_' + ''.join(which) + '.json', 'w'), ensure_ascii=False, indent=0)
