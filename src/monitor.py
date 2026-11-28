"""Local single-run monitor. No external assets, no arbitrary command endpoint."""
import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

class Monitor:
    def __init__(self, controller, port=0):
        token = secrets.token_urlsafe(32)
        template = Path(__file__).with_name('monitor.html').read_text(encoding='utf-8')
        class Handler(BaseHTTPRequestHandler):
            def setup(self):
                super().setup()
                self.connection.settimeout(3)
            def log_message(self,*args): pass
            def reply(self, status, data, content_type='application/json'):
                if not isinstance(data, bytes): data = json.dumps(data).encode()
                self.send_response(status)
                self.send_header('Content-Type',content_type)
                self.send_header('Content-Length',str(len(data)))
                self.send_header('Cache-Control','no-store')
                self.send_header('X-Content-Type-Options','nosniff')
                self.send_header('X-Frame-Options','DENY')
                self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'nonce-"+token+"'; style-src 'nonce-"+token+"'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
                self.end_headers(); self.wfile.write(data)
            def local(self):
                if self.headers.get('Host') != self.server.expected_host:
                    self.reply(403,{'error':'host denied'}); return False
                return True
            def do_GET(self):
                if not self.local(): return
                if self.path == '/':
                    self.reply(200, template.replace('__TOKEN__',token).encode(),'text/html; charset=utf-8')
                elif self.path == '/api/status': self.reply(200,controller.snapshot())
                else: self.reply(404,{'error':'not found'})
            def do_POST(self):
                if not self.local(): return
                if self.path != '/api/kill': self.reply(404,{'error':'not found'}); return
                if (self.headers.get('Origin') != 'http://'+self.server.expected_host or
                    not secrets.compare_digest(self.headers.get('X-Sentinel-Control',''),token) or
                    self.headers.get('Content-Length','0') != '0' or self.headers.get('Transfer-Encoding')):
                    self.reply(403,{'error':'control denied'}); return
                accepted = controller.kill()
                self.reply(202 if accepted else 409,{'kill_requested':accepted,'terminal':controller.snapshot()['terminal']})
        self.server = ThreadingHTTPServer(('127.0.0.1',port),Handler)
        self.server.expected_host = f'127.0.0.1:{self.server.server_port}'
        self.url = 'http://'+self.server.expected_host
        self.thread = threading.Thread(target=self.server.serve_forever,kwargs={'poll_interval':0.02},daemon=True)
    def __enter__(self): self.thread.start(); return self
    def __exit__(self,*exc): self.server.shutdown(); self.server.server_close(); self.thread.join(timeout=3)
