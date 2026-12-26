import subprocess, os, json, sys, pathlib, tempfile
ТУТ = pathlib.Path(__file__).resolve().parent.parent
env = dict(os.environ, NIGREDO_HOME=str(ТУТ/'дім3'))
інстр = {'17': str(ТУТ.parent/'ngr17.sh'), '18е': str(ТУТ.parent/'нгр18_еталон.sh'), '18а': str(ТУТ.parent/'ngr18.sh')}
ПРИБРАТИ = {"час","запуск","хеш","попередній","версія","інтерпретатор","тривалість"}
def норм(шлях):
    out=[]
    try:
        for l in open(шлях, encoding='utf-8'):
            d=json.loads(l)
            for k in ПРИБРАТИ: d.pop(k,None)
            out.append(json.dumps(d,ensure_ascii=False,sort_keys=True))
    except FileNotFoundError: return None
    return out
файли = sorted(str(p) for к in sys.argv[1:] for p in pathlib.Path(к).rglob('*.ngr'))
тд = pathlib.Path(tempfile.mkdtemp(prefix='сум-', dir=ТУТ/'р3'))
n=0; розб=[]
for f in файли:
    p = pathlib.Path(f); рез={}
    for к,т in інстр.items():
        слід = тд/f'{n}.{к}.jsonl'
        try:
            r = subprocess.run([т, p.name, '--слід', str(слід)], cwd=p.parent, env=env, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
            рез[к]=(r.returncode, r.stdout, r.stderr.replace(str(слід),'СЛІД'), норм(слід))
        except subprocess.TimeoutExpired:
            рез[к]=('timeout','','',None)
    n+=1
    a=рез['17']
    for к in ('18е','18а'):
        b=рез[к]
        if a[:3]!=b[:3]: розб.append((f,к,'вивід/код',a[0],b[0],(a[1]+a[2])[:200],(b[1]+b[2])[:200]))
        elif a[3]!=b[3]: розб.append((f,к,'слід',a[0],b[0],'',''))
print('програм', n, 'розбіжностей', len(розб))
for x in розб: print(x)
