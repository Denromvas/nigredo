#!/usr/bin/env python3
"""ІМІТАЦІЯ «загальнодоступного» хоста: quota.test (як його розвʼязав би справжній резолвер — через IDNA) → 127.0.0.2,
а 127.0.0.2 вважаємо загальнодоступною (лише ця адреса; решта перевірки — без змін). Так моделюємо справжній сайт."""
import socket, sys
sys.path.insert(0, os.environ.get('FZ','/home/claude/суд18/заморожена4')+'/interpreter')
import nigredo
real, rp = socket.getaddrinfo, nigredo._ip_public
def fake(host, port, *a, **k):
    if isinstance(host, str):
        try: h = host.encode('idna').decode().lower()
        except UnicodeError: h = host
        if h.rstrip('.') == 'quota.test':
            return real('127.0.0.2', port, *a, **k)
    return real(host, port, *a, **k)
socket.getaddrinfo = fake
nigredo._ip_public = lambda t: True if t == '127.0.0.2' else rp(t)
sys.exit(nigredo.entry())
