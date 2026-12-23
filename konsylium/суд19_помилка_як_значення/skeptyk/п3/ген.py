import sys, subprocess, os
E='/home/claude/суд19/суд/нгр17_еталон.sh'
env=dict(os.environ, NIGREDO_HOME='/home/claude/суд19/суд/skeptyk/дім', PYTHONDONTWRITEBYTECODE='1')
base='ж🜁ꙮабвгд'
bad=0; n=0
for m in (47,50,60,64,100,333,1000):
    for L in sorted({1,2,5,10,m//4,m//3,m//2-30,m//2-3,m//2,m-40,m-20,m-2}):
        if L<1 or L+1>m: continue
        s=(base*(L//len(base)+1))[:L]
        for kind,arg in (('рядок',f'「{s}」'),('словник',f'『「k」 「{s}」』')):
            p=f'🜂\n← р ξ ☠ {arg}\n» 【§ р 「обрізано」 ρ § р 「текст」】\n» 「далі」\n'
            open('г.ngr','w',encoding='utf-8').write(p)
            r=subprocess.run([E,'--розмір',str(m),'г.ngr'],capture_output=True,text=True,env=env)
            n+=1
            ok = r.returncode==0 and r.stdout.endswith('далі\n')
            if not ok:
                bad+=1; print('СТОП',m,L,kind,(r.stdout+r.stderr).strip()[-150:])
print('запусків',n,'зупинок',bad)
