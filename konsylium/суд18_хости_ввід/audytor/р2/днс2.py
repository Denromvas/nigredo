"""Імітація DNS і зʼєднань: імʼя, що після IDNA (як його кодує сам socket) дорівнює pub.test, розвʼязується в
93.184.215.14; зʼєднання не роблю — лише друкую адресу. python3 -B днс2.py ТЕКА ПРОГРАМА [прапорці]"""
import sys, socket
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
real = socket.getaddrinfo
def fake(host, port, *a, **k):
    h = host.encode('idna').decode() if isinstance(host, str) else host
    if h == 'pub.test':
        print(f'[днс] {host!r} → (IDNA) {h} → 93.184.215.14', file=sys.stderr)
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('93.184.215.14', port or 0))]
    return real(host, port, *a, **k)
def conn(addr, *a, **k):
    print(f'[зʼєднання] {addr}', file=sys.stderr); raise OSError('заглушка')
socket.getaddrinfo = fake; socket.create_connection = conn
import nigredo
sys.argv = ['ngr'] + sys.argv[2:]
sys.exit(nigredo.entry())
