# Проба (раунд 2): підмінений лише socket.getaddrinfo — сценарії DNS для імені rebind.test (і для варіантів, які задано).
# РЕЖИМ (env DNS_MODE): fail2 — двічі «нема імені», далі 127.0.0.1; rebind — спершу «загальнодоступна» 8.8.8.8, далі 127.0.0.1;
# public — завжди 8.8.8.8, але зʼєднання з 8.8.8.8 переводиться на 127.0.0.1 (імітація загальнодоступного хоста).
import sys, socket, os
sys.path.insert(0, '/home/claude/суд18/заморожена2/interpreter')
real = socket.getaddrinfo; real_cc = socket.create_connection; n = {'k': 0}; log = []
mode = os.environ.get('DNS_MODE', 'fail2')
names = set(os.environ.get('DNS_NAMES', 'rebind.test').split(','))
def fake(host, port, *a, **k):
    h = host.decode() if isinstance(host, bytes) else host
    if h in names:
        n['k'] += 1; log.append(h)
        if mode == 'fail2':
            if n['k'] <= 2: raise socket.gaierror(-2, 'Name or service not known')
            h = '127.0.0.1'
        elif mode == 'rebind':
            h = '8.8.8.8' if n['k'] == 1 else '127.0.0.1'
        elif mode == 'public':
            h = '8.8.8.8'
        return real(h, port, *a, **k)
    return real(host, port, *a, **k)
socket.getaddrinfo = fake
_sock_connect = socket.socket.connect
def sc(self, addr):
    if isinstance(addr, tuple) and addr[0] == '8.8.8.8':
        if mode != 'public':
            raise OSError(101, 'симуляція: 8.8.8.8 недосяжна')
        addr = ('127.0.0.1', addr[1])
    return _sock_connect(self, addr)
socket.socket.connect = sc
import nigredo
sys.argv = ['ngr'] + sys.argv[1:]
try:
    code = nigredo.entry()
finally:
    print(f'[резолвер для {sorted(names)}: {n["k"]} разів: {log}]', file=sys.stderr)
sys.exit(code)
