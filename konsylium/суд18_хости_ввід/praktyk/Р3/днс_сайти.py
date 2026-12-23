#!/usr/bin/env python3
"""ІМІТАЦІЯ інтернету: a/b/c.site.test → 127.0.0.2 (вважаємо загальнодоступною), inner.site.test → 10.0.0.5 → насправді
внутрішня, nodns.site.test — не розвʼязується. Інтерпретатор — без змін, лише резолвер і «127.0.0.2 публічна»."""
import socket, sys
sys.path.insert(0, os.environ.get('FZ','/home/claude/суд18/заморожена4')+'/interpreter')
import nigredo
real, rp = socket.getaddrinfo, nigredo._ip_public
M = {'a.site.test': '127.0.0.2', 'b.site.test': '127.0.0.2', 'c.site.test': '127.0.0.2', 'inner.site.test': '10.0.0.5'}
def fake(host, port, *a, **k):
    h = host.lower().rstrip('.') if isinstance(host, str) else host
    if h in M: return real(M[h], port, *a, **k)
    if h == 'nodns.site.test': raise socket.gaierror(socket.EAI_NONAME, 'Name or service not known')
    return real(host, port, *a, **k)
socket.getaddrinfo = fake
nigredo._ip_public = lambda t: True if t == '127.0.0.2' else rp(t)
sys.exit(nigredo.entry())
