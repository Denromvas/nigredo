import json,sys
DROP={'версія','інтерпретатор','час','запуск','попередній','хеш','програма','тека','дозволи_власника','повтор'}
def load(f):
    out=[]
    for l in open(f,encoding='utf-8'):
        if l.strip():
            d=json.loads(l); out.append({k:v for k,v in d.items() if k not in DROP})
    return out
a,b=load(sys.argv[1]),load(sys.argv[2])
if a==b: print('сліди однакові (без версії/хешів/часу)', len(a)); sys.exit(0)
for i,(x,y) in enumerate(zip(a,b)):
    if x!=y: print('різниця в записі',i+1,'\n A:',json.dumps(x,ensure_ascii=False)[:600],'\n B:',json.dumps(y,ensure_ascii=False)[:600])
if len(a)!=len(b): print('довжини',len(a),len(b))
sys.exit(1)
