import http.server, socketserver, threading, sys, socket, os
LOG = sys.argv[1]
class H(http.server.BaseHTTPRequestHandler):
    def _h(self):
        with open(LOG, 'a') as f: f.write(f'{self.server.server_address} {self.command} {self.path} Host={self.headers.get("Host")}\n')
        b = 'привіт'.encode(); self.send_response(200); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    do_GET = do_POST = _h
    def log_message(self, *a): pass
class S4(socketserver.ThreadingTCPServer): allow_reuse_address = True
class S6(S4): address_family = socket.AF_INET6
srvs = []
for fam, addr in [(S4, ('127.0.0.1', 80)), (S4, ('127.0.0.1', 8099)), (S6, ('::1', 80)), (S6, ('::1', 8099)), (S4, ('0.0.0.0', 8098))]:
    try: srvs.append(fam(addr, H))
    except OSError as e: print('не вдалося', addr, e, flush=True)
for s in srvs: threading.Thread(target=s.serve_forever, daemon=True).start()
print('pid', os.getpid(), flush=True)
threading.Event().wait()
