#!/usr/bin/env python3
"""ІМІТАЦІЯ: mix.test дає дві адреси — загальнодоступну й 127.0.0.1 (порядок за MODE); empty.test — перша відповідь порожній список, далі 127.0.0.1."""
import os, socket, sys
real, n = socket.getaddrinfo, [0]
def fake(host, port, *a, **k):
    h = host.lower().rstrip('.') if isinstance(host, str) else host
    if h == 'mix.test':
        r = real('93.184.216.34', port, *a, **k) + real('127.0.0.1', port, *a, **k)
        return r if os.environ.get('MODE') == 'pub' else r[::-1]
    if h == 'empty.test':
        n[0] += 1
        sys.stderr.write(f'[днс: виклик {n[0]} для {host}]\n')
        return [] if n[0] <= int(os.environ.get('EMPTY', '1')) else real('127.0.0.1', port, *a, **k)
    return real(host, port, *a, **k)
socket.getaddrinfo = fake
sys.path.insert(0, os.environ.get('FZ','/home/claude/суд18/заморожена4')+'/interpreter')
import nigredo
sys.exit(nigredo.entry())
