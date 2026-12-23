"""Імітація загальнодоступного хоста: імена *.pub.test і pub.test (після IDNA, як їх розвʼязує сокет) — 93.184.216.34,
а зʼєднання з 93.184.216.34 — насправді з 127.0.0.1 (лічильник). python3 -B публічний.py -- аргументи ngr…"""
import sys, socket
sys.path.insert(0, '/home/claude/суд18/заморожена3/interpreter')
argv = sys.argv[2:]
real_gai, real_cc, seen = socket.getaddrinfo, socket.create_connection, []
def norm(h):
    try:
        return h.encode('idna').decode().lower()
    except Exception:
        return h
def fake(host, port, *a, **k):
    if isinstance(host, str):
        n = norm(host).rstrip('.')
        if n in ('pub.test', 'xn--e1afmkfd.test') or n.endswith('.pub.test'):
            seen.append(host)
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('93.184.216.34', port or 0))]
    return real_gai(host, port, *a, **k)
def cc(addr, *a, **k):
    if addr[0] == '93.184.216.34':
        addr = ('127.0.0.1', addr[1])
    return real_cc(addr, *a, **k)
socket.getaddrinfo, socket.create_connection = fake, cc
import nigredo
sys.argv = ['ngr'] + argv
try:
    code = nigredo.entry()
finally:
    print(f'[розвʼязано: {seen}]', file=sys.stderr)
sys.exit(code)
