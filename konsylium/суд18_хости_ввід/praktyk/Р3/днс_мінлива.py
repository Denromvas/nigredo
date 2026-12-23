#!/usr/bin/env python3
"""ІМІТАЦІЯ мінливого DNS (не зміна інтерпретатора): заморожений nigredo без змін, лише socket.getaddrinfo для імені
flap.test перші N разів дає збій (як SERVFAIL/таймаут), потім — 127.0.0.1. Так поводиться DNS нападника."""
import os, socket, sys
N = int(os.environ.get('FLAP_FAILS', '1'))
real, n = socket.getaddrinfo, [0]
def fake(host, port, *a, **k):
    if isinstance(host, str) and host.lower().rstrip('.') == 'flap.test':
        n[0] += 1
        sys.stderr.write(f'[днс: виклик {n[0]} для {host}]\n')
        if n[0] <= N:
            raise socket.gaierror(socket.EAI_AGAIN, 'Temporary failure in name resolution')
        return real('127.0.0.1', port, *a, **k)
    return real(host, port, *a, **k)
socket.getaddrinfo = fake
sys.path.insert(0, os.environ.get('FZ','/home/claude/суд18/заморожена4')+'/interpreter')
import nigredo
sys.exit(nigredo.entry())
