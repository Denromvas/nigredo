import subprocess, os, sys, pathlib, json
ТУТ = pathlib.Path(__file__).resolve().parent.parent
дім = ТУТ/'дім2'; дім.mkdir(exist_ok=True)
env = dict(os.environ, NIGREDO_HOME=str(дім))
інстр = {
 'старе_е': ['python3','/home/claude/суд20/заморожена/interpreter/ngr.py'],
 'нове_е': [str(ТУТ.parent/'нгр18_еталон.sh')],
 'нове_а': [str(ТУТ.parent/'ngr18.sh')],
 'альбедо': [str(ТУТ.parent/'альбедо18.sh')],
}
файли = sorted(p for p in ТУТ.glob('*.ngr'))
for f in файли:
    рез={}
    for к,т in інстр.items():
        try:
            r=subprocess.run(т+[f.name],cwd=ТУТ,env=env,capture_output=True,text=True,timeout=120,stdin=subprocess.DEVNULL)
            рез[к]=(r.returncode,r.stdout,r.stderr)
        except subprocess.TimeoutExpired: рез[к]=('t','','')
    позн=[]
    if рез['старе_е']!=рез['нове_е']: позн.append('СТАРЕ≠НОВЕ')
    if рез['нове_е']!=рез['нове_а']: позн.append('Е≠А')
    al=рез['альбедо']
    if al[:2]!=рез['нове_е'][:2]: позн.append(f'АЛЬБ({al[0]})')
    print(f.name, рез['старе_е'][0], рез['нове_е'][0], рез['нове_а'][0], al[0], ' '.join(позн))
    if 'СТАРЕ≠НОВЕ' in позн or 'Е≠А' in позн:
        for к in ('старе_е','нове_е','нове_а'):
            print('   ',к, repr((рез[к][1]+рез[к][2])[-400:]))
