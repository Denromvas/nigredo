import http.server, socket, sys, threading
port=int(sys.argv[1]); log=sys.argv[2]; addr=sys.argv[3] if len(sys.argv)>3 else '0.0.0.0'
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        with open(log,'a') as f: f.write(f'{self.client_address[0]} {self.command} {self.headers.get("Host")} {self.path}\n')
        b=b'OK-LICHYLNYK'; self.send_response(200); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
    do_POST=do_GET
    def log_message(self,*a): pass
class S(http.server.ThreadingHTTPServer):
    pass
S((addr,port),H).serve_forever()
