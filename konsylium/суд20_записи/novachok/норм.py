import json,sys
for l in open(sys.argv[1]):
    d=json.loads(l)
    for k in ("час","запуск","хеш","попередній","sha256","програма","тривалість","мс"):
        d.pop(k,None)
    print(json.dumps(d,ensure_ascii=False,sort_keys=True))
