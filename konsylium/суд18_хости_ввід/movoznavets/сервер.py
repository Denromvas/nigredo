import http.server, sys
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        with open(sys.argv[2], 'a') as f: f.write(f'{self.command} {self.headers.get("Host")} {self.path}\n')
        b = b'OK-LOCAL'; self.send_response(200); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    do_POST = do_GET
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer((sys.argv[3] if len(sys.argv)>3 else '127.0.0.1', int(sys.argv[1])), H).serve_forever()
