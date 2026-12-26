import pathlib, random, sys
random.seed(20)
src = pathlib.Path(sys.argv[1]); out = pathlib.Path(sys.argv[2]); out.mkdir(exist_ok=True)
n=0
for f in sorted(src.rglob('*.ngr')):
    try: lines = f.read_text(encoding='utf-8').split('\n')
    except Exception: continue
    idx = [i for i,l in enumerate(lines) if l.strip() and i>0 and not l.strip().startswith('※')]
    for i in random.sample(idx, min(6, len(idx))):
        m = lines[:]; m[i] = m[i] + random.choice([' 99', ' 「x」', ' 【1】', ' 『「k」 1』'])
        (out/f'{n:05d}.ngr').write_text('\n'.join(m), encoding='utf-8'); n+=1
print(n)
