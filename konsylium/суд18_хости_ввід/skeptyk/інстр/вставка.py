import os,pty,select,time,sys
n=int(sys.argv[1]); prog=sys.argv[2:]
pid,fd=pty.fork()
if pid==0: os.execvp(prog[0],prog)
time.sleep(0.8)
data=('x'*(n-10)+'КІНЕЦЬ-ЛІН').encode()+b'\n'
for i in range(0,len(data),256): os.write(fd,data[i:i+256]); time.sleep(0.01)
out=b''; t=time.time(); ended=False
while time.time()-t<8:
    r,_,_=select.select([fd],[],[],0.2)
    if r:
        try: d=os.read(fd,65536)
        except OSError: ended=True; break
        if not d: ended=True; break
        out+=d
if not ended:
    os.write(fd,b'\x04'); time.sleep(1)
    try: out+=os.read(fd,65536)
    except OSError: pass
import signal
try: os.kill(pid,signal.SIGKILL)
except: pass
_,st=os.waitpid(pid,0)
s=out.decode('utf-8','replace').replace('x','')
print('завершився сам:',ended,'| хвіст виводу:',repr(s[-160:]))
