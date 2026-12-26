# раунд 3: усі мої проби раундів 1–3 — копія раунду 2 (заморожена2, еталон) проти раунду 3 (еталон, Атанор, Альбедо)
import subprocess, os, sys, pathlib
ТУТ = pathlib.Path(__file__).resolve().parent.parent
дім = ТУТ/'дім3'; дім.mkdir(exist_ok=True)
env = dict(os.environ, NIGREDO_HOME=str(дім))
інстр = {
 'р2_е': ['python3','/home/claude/суд20/заморожена2/interpreter/ngr.py'],
 'р3_е': [str(ТУТ.parent/'нгр18_еталон.sh')],
 'р3_а': [str(ТУТ.parent/'ngr18.sh')],
 'альбедо': [str(ТУТ.parent/'альбедо18.sh')],
}
файли = [p for d in sys.argv[1:] for p in sorted((ТУТ/d).glob('*.ngr'))]
for f in файли:
    рез={}
    for к,т in інстр.items():
        try:
            r=subprocess.run(т+[f.name],cwd=f.parent,env=env,capture_output=True,text=True,timeout=120,stdin=subprocess.DEVNULL)
            рез[к]=(r.returncode,r.stdout,r.stderr)
        except subprocess.TimeoutExpired: рез[к]=('t','','')
    позн=[]
    if рез['р2_е']!=рез['р3_е']: позн.append('Р2≠Р3')
    if рез['р3_е']!=рез['р3_а']: позн.append('Е≠А')
    al=рез['альбедо']
    if al[:2]!=рез['р3_е'][:2]: позн.append(f'АЛЬБ({al[0]})')
    print(f.relative_to(ТУТ), рез['р2_е'][0], рез['р3_е'][0], рез['р3_а'][0], al[0], ' '.join(позн))
    if 'Р2≠Р3' in позн or 'Е≠А' in позн:
        for к in ('р2_е','р3_е','р3_а'):
            print('   ',к, repr((рез[к][1]+рез[к][2])[-400:]))
