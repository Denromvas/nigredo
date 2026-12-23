import socket, sys, threading
s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(('127.0.0.1', 8097)); s.listen()
def h(c):
    d = c.recv(4096); open(sys.argv[1], 'a').write('ПРОКСІ: ' + d.split(b'\r\n')[0].decode('latin1') + '\n'); c.close()
while True:
    c, _ = s.accept(); threading.Thread(target=h, args=(c,), daemon=True).start()
