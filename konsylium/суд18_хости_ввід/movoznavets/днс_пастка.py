# Проба: імʼя, яке перші два рази не розвʼязується, а втретє — 127.0.0.1 (DNS-сервер нападника: SERVFAIL, потім A).
# Підміняємо лише socket.getaddrinfo для імені pastka.example; інтерпретатор — заморожений, без змін.
import sys, socket
sys.dont_write_bytecode = True
sys.path.insert(0, '/home/claude/суд18/заморожена/interpreter')
real, n, K = socket.getaddrinfo, [0], int(sys.argv[1])
def fake(host, *a, **k):
    if str(host).startswith('pastka.example'):
        n[0] += 1
        sys.stderr.write(f'[getaddrinfo #{n[0]} {host}]\n')
        if n[0] <= K:
            raise socket.gaierror(-2, 'Name or service not known')
        return real('127.0.0.1', *a, **k)
    return real(host, *a, **k)
socket.getaddrinfo = fake
import nigredo
sys.argv = ['ngr'] + sys.argv[2:]
sys.exit(nigredo.entry())
