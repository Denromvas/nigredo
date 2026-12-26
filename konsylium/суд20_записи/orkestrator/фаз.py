#!/usr/bin/env python3
"""Невеликий перебір: програми з формами ς і ті самі з літералами; еталон проти Атанора й форма проти літерала."""
import random, subprocess, os, pathlib, json, shutil, sys
D = pathlib.Path(__file__).resolve().parent
ENV = dict(os.environ, NIGREDO_HOME=os.environ.get('NIGREDO_HOME', str(D / 'дім2')))
F = D / 'фаз2'; F.mkdir(exist_ok=True)
R = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 50
FIELDS = ['вид', 'рядок', 'назва', 'ціна', 'діти', 'мітка', 'вага']
def gen():
    forms = {}
    lines = ['🜂 「перебір записів」']
    lit = ['🜂 「перебір записів」']
    for i in range(R.randint(1, 3)):
        nm = f'форма{i}'
        fs = R.sample(FIELDS, R.randint(1, 4))
        forms[nm] = fs
        lines.append(f'ς {nm} 『{" ".join(fs)}』' if R.random() < 0.5 else 'ς ' + nm + ' 『\n' + '\n'.join('  ' + f for f in fs) + '\n』')
        lit.append(f'← {nm} ∅')
    def val(d, lit_mode):
        c = R.random()
        if d > 3 or c < 0.3:
            return R.choice(['1', '2.5', '「а」', '∅', '●', '≈ 7 0.6', '「б」', '【1 2】'])
        if c < 0.75:
            nm = R.choice(list(forms))
            args = [val(d + 1, lit_mode) for _ in forms[nm]]
            if lit_mode:
                return '『' + ' '.join(f'「{f}」 {a}' for f, a in zip(forms[nm], args)) + '』'
            return nm + ' ' + ' '.join(args)
        if c < 0.85:
            return '【' + val(d + 1, lit_mode) + ' ' + val(d + 1, lit_mode) + '】'
        return '＋ 1 ρ 【' + val(d + 1, lit_mode) + '】'
    body = []
    for j in range(R.randint(2, 6)):
        st = R.getstate()
        a = val(0, False)
        R.setstate(st)
        b = val(0, True)
        kind = R.choice(['» μ 【1 2】 λx {}', '» {}', '» ± {}', '» Δ {}', '» ⇅ 【{0} {0}】 λp τ p', '» ＝ {0} {0}', '» ⚗ 【{0}】 0.5',
                         '» Σ 【1 2 3】 0 Λa x ＋ a ρ Δ {}', '← в{j} {}'.replace('{j}', str(j)), '» ☂ {} λe 0'])
        body.append((kind.format(a), kind.format(b)))
    return '\n'.join(lines + [x for x, _ in body]) + '\n', '\n'.join(lit + [y for _, y in body]) + '\n'
DROP = ('час', 'запуск', 'хеш', 'попередній', 'програма', 'sha256', 'інтерпретатор')
def run(t, p):
    tf = p.with_suffix('.' + t + '.jsonl')
    for f in (tf, tf.with_name(tf.name + '.дані')):
        if f.is_dir(): shutil.rmtree(f)
        elif f.exists(): f.unlink()
    r = subprocess.run([str(D.parent / t), '--слід', str(tf), str(p)], capture_output=True, text=True, env=ENV)
    tr = [{k: v for k, v in json.loads(x).items() if k not in DROP} for x in tf.read_text().splitlines() if x.strip()] if tf.exists() else None
    interp = json.loads(tf.read_text().splitlines()[0]).get('інтерпретатор', '') if tf.exists() and tf.read_text().strip() else ''
    return (r.returncode, r.stdout, r.stderr[-300:], tr), interp
bad, native, ok = 0, 0, 0
for k in range(N):
    a, b = gen()
    pa, pb = F / f'ф{k:03d}.ngr', F / f'л{k:03d}.ngr'
    pa.write_text(a, encoding='utf-8'); pb.write_text(b, encoding='utf-8')
    ea, _ = run('нгр18_еталон.sh', pa)
    aa, ia = run('ngr18.sh', pa)
    eb, _ = run('нгр18_еталон.sh', pb)
    native += ia.startswith('атанор')
    ok += ea[0] == 0
    if ea != aa:
        bad += 1; print('ЕТАЛОН≠АТАНОР', pa.name, ea[0], aa[0], ea[2][-150:], aa[2][-150:])
    if ea[:3] != eb[:3] or ea[3] != eb[3]:
        bad += 1
        d = [(i, x, y) for i, (x, y) in enumerate(zip(ea[3] or [], eb[3] or [])) if x != y][:1]
        print('ФОРМА≠ЛІТЕРАЛ', pa.name, ea[0], eb[0], repr(ea[2][-120:]), repr(eb[2][-120:]), json.dumps(d, ensure_ascii=False)[:300])
print(f'програм {N}; код 0: {ok}; Атанор сам: {native}; розбіжностей {bad}')
