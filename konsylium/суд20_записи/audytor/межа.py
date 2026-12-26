import subprocess,sys,os
os.environ['NIGREDO_HOME']=os.path.abspath('home')
def ok(sh,f,flag,n):
    p=subprocess.run([sh,f,flag,str(n)],capture_output=True,text=True); return p.returncode==0,p
for sh in sys.argv[3:]:
  for f in sys.argv[2].split(','):
    lo,hi=1,10**8
    while lo<hi:
        m=(lo+hi)//2
        if ok(sh,f,sys.argv[1],m)[0]: hi=m
        else: lo=m+1
    p=ok(sh,f,sys.argv[1],lo-1)[1]
    print(sh,f,sys.argv[1],'мінімум',lo,'| при',lo-1,':',p.stderr.strip()[:200].replace('\n',' '))
