# Проба: api.example (у будь-якому написанні, яке IDNA зводить до api.example) — «загальнодоступна» 93.184.216.34;
# зʼєднання з 93.184.216.34:8099 перенаправлено на 127.0.0.1:8099 (там мій лічильник) — імітація загальнодоступного сервера.
import sys, socket
sys.dont_write_bytecode = True
sys.path.insert(0, '/home/claude/суд18/заморожена4/interpreter')
real_gai, real_cc = socket.getaddrinfo, socket.create_connection
PUB = '93.184.216.34'
def norm(h):
    try: return h.encode('idna').decode().rstrip('.').lower()
    except Exception: return h
def fake(host, port, *a, **k):
    if isinstance(host, str) and norm(host) == 'api.example':
        sys.stderr.write(f'[getaddrinfo {host!r}]\n')
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, '', (PUB, port or 0))]
    return real_gai(host, port, *a, **k)
def cc(addr, *a, **k):
    h, p = addr[:2]
    ip = fake(h, p)[0][4][0] if isinstance(h, str) and norm(h) == 'api.example' else h
    if ip == PUB:
        return real_cc(('127.0.0.1', p), *a, **k)
    return real_cc(addr, *a, **k)
socket.getaddrinfo, socket.create_connection = fake, cc
import nigredo
sys.argv = ['ngr'] + sys.argv[1:]
sys.exit(nigredo.entry())
