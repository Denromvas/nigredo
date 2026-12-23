#!/usr/bin/env python3
"""Сервер «сайтів» на 0.0.0.0:18545: сторінка залежить від Host; кожен запит — у журнал."""
import http.server, sys
log = sys.argv[1]
PAGES = {
 'a.site.test': '<a href="http://b.site.test:18545/">b</a> <a href="http://127.0.0.1:18545/admin">адмінка</a> <a href="http://c.site.test:18545/">c</a>',
 'b.site.test': '<a href="http://localhost:18545/секрет">лок</a> <a href="http://inner.site.test:18545/">inner</a> <a href="http://a.site.test:18545/">a</a>',
 'c.site.test': '<a href="http://b.site.test:18545/дубль">b2</a> <a href="http://nodns.site.test:18545/">nodns</a>',
}
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        h = (self.headers.get('Host') or '').split(':')[0]
        open(log, 'a').write(f'{self.client_address[0]} {h} {self.path}\n')
        body = PAGES.get(h, 'ВНУТРІШНЄ').encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(('0.0.0.0', 18545), H).serve_forever()
