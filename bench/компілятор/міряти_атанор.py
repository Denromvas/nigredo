import subprocess, time, json, sys, os
A='/home/claude/nigredo/athanor/target/x86_64-unknown-linux-gnu/release/athanor'
os.chdir('/tmp/вм'); os.environ['NIGREDO_HOME']='/tmp/вм/дім'; os.makedirs('/tmp/вм/дім',exist_ok=True)
def best(cmd, n=3):
    ts=[]; out=''
    for _ in range(n):
        t=time.perf_counter(); r=subprocess.run(cmd,capture_output=True,text=True); ts.append(time.perf_counter()-t)
        out=(r.stdout.strip() or r.stderr.strip()[-200:])
    return min(ts), out
for t in sys.argv[1:]:
    import shutil
    for x in (f'{t}.jsonl', f'{t}.jsonl.дані'):
        shutil.rmtree(x, ignore_errors=True) if os.path.isdir(x) else (os.remove(x) if os.path.exists(x) else None)
    subprocess.run([A,'--кроки','1000000000000','--розмір','1000000000','--слід',f'{t}.jsonl',f'{t}.ngr'],capture_output=True)
    steps=json.loads(open(f'{t}.jsonl').read().splitlines()[-1]).get('кроків')
    ta, oa = best([A,'--кроки','1000000000000','--розмір','1000000000',f'{t}.ngr'])
    tp, op = best(['python3',f'{t}.py'])
    print(f'{t}: атанор {ta:.3f} с, python {tp:.3f} с, вивід {oa} / {op}, кроків {steps}')
