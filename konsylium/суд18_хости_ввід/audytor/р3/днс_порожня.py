"""Імітація ворожого DNS (rebinding) у процесі інтерпретатора: перша відповідь для reb.test — загальнодоступна
адреса 93.184.215.14 (зʼєднання з нею немає: її бачить лише перевірка), кожна наступна — 127.0.0.1.
python3 -B днс.py ТЕКА_ІНТЕРПРЕТАТОРА ПРОГРАМА [прапорці]"""
import sys, socket
sys.dont_write_bytecode = True
d = sys.argv[1]; sys.path.insert(0, d)
real = socket.getaddrinfo
n = [0]
def fake(host, port, *a, **k):
    if isinstance(host, str) and host.lower().startswith('reb.test'):
        n[0] += 1
        ip = None if n[0] == 1 else "127.0.0.1"
        print(f'[днс] №{n[0]} {host} → {ip}', file=sys.stderr)
        return [] if ip is None else [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port or 0))]
    return real(host, port, *a, **k)
socket.getaddrinfo = fake
import nigredo
sys.argv = ['ngr'] + sys.argv[2:]
sys.exit(nigredo.entry())
