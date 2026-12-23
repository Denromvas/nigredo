# моделює резолвер: rebind.test — спершу загальнодоступна адреса, далі 127.0.0.1; multi.test — обидві одразу
import socket, sys, runpy, os
_orig = socket.getaddrinfo
n = {'c': 0}
LOG = os.environ.get('REBIND_LOG')
def fake(host, port, *a, **k):
    h = host.decode() if isinstance(host, bytes) else host
    if h in ('rebind.test', 'multi.test', 'later.test'):
        n['c'] += 1
        if h == 'rebind.test': ip = '192.88.99.1' if n['c'] == 1 else '127.0.0.1'
        elif h == 'later.test': ip = '192.88.99.1' if n['c'] <= 2 else '127.0.0.1'
        else: ip = None
        if LOG: open(LOG, 'a').write(f'getaddrinfo #{n["c"]} {h} → {ip or "обидві"}\n')
        p = int(port) if port else 0
        res = []
        for x in ([ip] if ip else ['192.88.99.1', '127.0.0.1']):
            res.append((socket.AF_INET, socket.SOCK_STREAM, 6, '', (x, p)))
        return res
    return _orig(host, port, *a, **k)
socket.getaddrinfo = fake
sys.argv = [sys.argv[1]] + sys.argv[2:]
runpy.run_path(sys.argv[0], run_name='__main__')
