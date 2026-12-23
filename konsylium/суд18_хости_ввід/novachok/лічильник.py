import http.server, sys, socketserver
LOG = sys.argv[2]
class H(http.server.BaseHTTPRequestHandler):
    def _h(self):
        with open(LOG, 'a') as f: f.write(f"{self.command} {self.path} Host={self.headers.get('Host')}\n")
        b = 'лічильник: ' + self.path
        b = b.encode()
        if self.command == 'CONNECT':
            self.send_response(403); self.end_headers(); return
        self.send_response(200); self.send_header('Content-Type','text/plain; charset=utf-8'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    do_GET = do_POST = do_CONNECT = _h
    def log_message(self, *a): pass
class S(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True
S((sys.argv[3] if len(sys.argv)>3 else '127.0.0.1', int(sys.argv[1])), H).serve_forever()
