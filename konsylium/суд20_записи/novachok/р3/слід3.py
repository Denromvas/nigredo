# слід (без часу/хешів) і вивід: еталон раунду 2 проти еталона й Атанора раунду 3
import subprocess, os, json, sys, pathlib, tempfile
ТУТ = pathlib.Path(__file__).resolve().parent.parent
env = dict(os.environ, NIGREDO_HOME=str(ТУТ/'дім3'))
інстр = {'р2': ['python3','/home/claude/суд20/заморожена2/interpreter/ngr.py'], 'р3е': [str(ТУТ.parent/'нгр18_еталон.sh')], 'р3а': [str(ТУТ.parent/'ngr18.sh')]}
ПРИБРАТИ = {"час","запуск","хеш","попередній","версія","інтерпретатор","тривалість"}
def норм(ш):
    try: return [json.dumps({k:v for k,v in json.loads(l).items() if k not in ПРИБРАТИ},ensure_ascii=False,sort_keys=True) for l in open(ш,encoding='utf-8')]
    except FileNotFoundError: return None
тд = pathlib.Path(tempfile.mkdtemp(prefix='слід-', dir=ТУТ/'р3')); n=0; розб=0
for d in sys.argv[1:]:
  for p in sorted((ТУТ/d).glob('*.ngr')):
    рез={}
    for к,т in інстр.items():
        s=тд/f'{n}.{к}.jsonl'
        r=subprocess.run(т+[p.name,'--слід',str(s)],cwd=p.parent,env=env,capture_output=True,text=True,timeout=120,stdin=subprocess.DEVNULL)
        рез[к]=(r.returncode,r.stdout,r.stderr.replace(str(s),'СЛІД'),норм(s))
    n+=1
    for к in ('р3е','р3а'):
        if рез[к]!=рез['р2']: розб+=1; print('розб', p.name, к)
print('програм', n, 'розбіжностей', розб)
