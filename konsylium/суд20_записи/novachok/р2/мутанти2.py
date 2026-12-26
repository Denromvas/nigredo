import pathlib, random, sys
random.seed(21)
out = pathlib.Path(sys.argv[1]); out.mkdir(exist_ok=True); n=0
for d in sys.argv[2:]:
  for f in sorted(pathlib.Path(d).glob('*.ngr')):
    lines = f.read_text(encoding='utf-8').split('\n')
    if 'ς' not in ''.join(lines): continue
    idx = [i for i,l in enumerate(lines) if l.strip() and i>0 and not l.strip().startswith('※')]
    for i in idx:
        for op in ('+99','+лист','drop','+ς'):
            m = lines[:]
            if op=='+99': m[i] += ' 99'
            elif op=='+лист': m[i] += ' 【1 2】'
            elif op=='+ς': m[i] += ' ς'
            else:
                t = m[i].rstrip().rsplit(' ',1)
                if len(t)<2: continue
                m[i] = t[0]
            (out/f'{n:05d}.ngr').write_text('\n'.join(m), encoding='utf-8'); n+=1
print(n)
