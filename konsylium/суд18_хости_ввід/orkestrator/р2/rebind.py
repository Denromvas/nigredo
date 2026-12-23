"""Імітація ворожого резолвера: імʼя rebind.test перші N запитів — збій (SERVFAIL), далі — 127.0.0.1.
python3 -B rebind.py N -- аргументи ngr…"""
import sys, socket
sys.path.insert(0, '/home/claude/суд18/заморожена2/interpreter')
N = int(sys.argv[1]); argv = sys.argv[3:]
real, calls = socket.getaddrinfo, []
def fake(host, port, *a, **k):
    if isinstance(host, str) and host.startswith('rebind.test'):
        calls.append(host)
        if len(calls) <= N:
            raise socket.gaierror(socket.EAI_AGAIN, 'Temporary failure in name resolution')
        return real('127.0.0.1', port, *a, **k)
    return real(host, port, *a, **k)
socket.getaddrinfo = fake
import nigredo
sys.argv = ['ngr'] + argv
try:
    code = nigredo.entry()
finally:
    print(f'[резолвер: запитів rebind.test — {len(calls)}]', file=sys.stderr)
sys.exit(code)
