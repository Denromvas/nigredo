# Проба: резолвер, що двічі відповідає «немає такого імені», а втретє — 127.0.0.1 (DNS rebinding зі збоєм).
# Заморожений еталон імпортується лише на читання; підмінено ЛИШЕ socket.getaddrinfo для імені rebind.test.
import sys, socket
sys.path.insert(0, '/home/claude/суд18/заморожена/interpreter')
real = socket.getaddrinfo; n = {'k': 0}
def fake(host, *a, **k):
    if host == 'rebind.test':
        n['k'] += 1
        if n['k'] <= 2:
            raise socket.gaierror(-2, 'Name or service not known')
        host = '127.0.0.1'
    return real(host, *a, **k)
socket.getaddrinfo = fake
import nigredo
sys.argv = ['ngr'] + sys.argv[1:]
code = nigredo.entry()
print(f'[запитів до резолвера для rebind.test: {n["k"]}]', file=sys.stderr)
sys.exit(code)
