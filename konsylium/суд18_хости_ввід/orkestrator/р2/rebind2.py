"""Ворожий резолвер: імʼя rebind.test за послідовністю відповідей (p — загальнодоступна 93.184.216.34, l — 127.0.0.1,
f — збій, e — порожній список), далі — остання. python3 -B rebind2.py ПОСЛІДОВНІСТЬ -- аргументи ngr…"""
import sys, socket
sys.path.insert(0, '/home/claude/суд18/заморожена2/interpreter')
seq = sys.argv[1]; argv = sys.argv[3:]
real, calls = socket.getaddrinfo, []
def fake(host, port, *a, **k):
    if isinstance(host, str) and host.lower().startswith('rebind.test'):
        c = seq[min(len(calls), len(seq) - 1)]
        calls.append(c)
        if c == 'f':
            raise socket.gaierror(socket.EAI_AGAIN, 'Temporary failure in name resolution')
        if c == 'e':
            return []
        ip = '93.184.216.34' if c == 'p' else '127.0.0.1'
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, '', (ip, port or 0))]
    return real(host, port, *a, **k)
socket.getaddrinfo = fake
import nigredo
sys.argv = ['ngr'] + argv
try:
    code = nigredo.entry()
finally:
    print(f'[резолвер: {"".join(calls)}]', file=sys.stderr)
sys.exit(code)
