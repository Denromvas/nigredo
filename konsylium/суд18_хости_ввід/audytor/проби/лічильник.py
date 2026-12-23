import http.server, sys, urllib.parse
LOG = sys.argv[2]
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        open(LOG,'a').write(f'GET {self.path} host={self.headers.get("Host")}\n')
        self.send_response(200); self.send_header('Content-Type','text/plain; charset=utf-8'); self.end_headers(); self.wfile.write('СЕКРЕТ-ВНУТРІШНІЙ'.encode())
    def do_POST(self):
        n=int(self.headers.get('Content-Length') or 0); b=self.rfile.read(n)
        open(LOG,'a').write(f'POST {self.path} host={self.headers.get("Host")} body={b[:80]!r}\n')
        self.send_response(200); self.end_headers(); self.wfile.write(b'ok')
    def log_message(self,*a): pass
s=http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1])), H)
s.serve_forever()
