#!/usr/bin/env python3
"""ІМІТАЦІЯ DNS rebinding: перші N відповідей для rebind.test — загальнодоступна адреса, далі 127.0.0.1."""
import os, socket, sys
N = int(os.environ.get('PUB', '1'))
real, n = socket.getaddrinfo, [0]
def fake(host, port, *a, **k):
    if isinstance(host, str) and host.lower().rstrip('.') == 'rebind.test':
        n[0] += 1
        ip = '93.184.216.34' if n[0] <= N else '127.0.0.1'
        sys.stderr.write(f'[днс: виклик {n[0]} для {host} → {ip}]\n')
        return real(ip, port, *a, **k)
    return real(host, port, *a, **k)
socket.getaddrinfo = fake
sys.path.insert(0, os.environ.get('FZ','/home/claude/суд18/заморожена4')+'/interpreter')
import nigredo
sys.exit(nigredo.entry())
