# Проба раунду 2: підміняємо лише socket.getaddrinfo для імен *.example; інтерпретатор — заморожена4, без змін.
# Режими (argv[1]): fail:K — K разів gaierror, далі 127.0.0.1; rebind — перший раз публічна 93.184.216.34, далі 127.0.0.1;
# mix — [публічна, 127.0.0.1]; pub — завжди публічна (зʼєднання впаде, але видно, що запит пішов)
import sys, socket
sys.dont_write_bytecode = True
sys.path.insert(0, '/home/claude/суд18/заморожена4/interpreter')
real, n = socket.getaddrinfo, [0]
mode = sys.argv[1]
def fake(host, port, *a, **k):
    if str(host).endswith('.example'):
        n[0] += 1
        sys.stderr.write(f'[getaddrinfo #{n[0]} {host}]\n')
        if mode.startswith('fail:'):
            if n[0] <= int(mode[5:]):
                raise socket.gaierror(-2, 'Name or service not known')
            return real('127.0.0.1', port, *a, **k)
        if mode == 'rebind':
            if n[0] == 1:
                return [(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('93.184.216.34', port or 0))]
            return real('127.0.0.1', port, *a, **k)
        if mode == 'mix':
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('93.184.216.34', port or 0))] + real('127.0.0.1', port, *a, **k)
        if mode == 'mix2':
            return real('127.0.0.1', port, *a, **k) + [(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('93.184.216.34', port or 0))]
    return real(host, port, *a, **k)
socket.getaddrinfo = fake
import nigredo
sys.argv = ['ngr'] + sys.argv[2:]
sys.exit(nigredo.entry())
