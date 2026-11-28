"""Disposable loopback-only HTTP boundary; no recovery or admin routes exposed."""
import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import httpx
from .sentinel import strict_pairs, PolicyDenied

class OrderService:
    def __init__(self, sandbox):
        token = secrets.token_urlsafe(32)
        class Handler(BaseHTTPRequestHandler):
            def setup(self):
                super().setup()
                self.connection.settimeout(2)
            def log_message(self, *args):
                pass
            def reply(self, code, obj):
                data = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            def authorized(self):
                if not secrets.compare_digest(self.headers.get('Authorization', ''), 'Bearer '+token):
                    self.reply(403, {'error':'denied'})
                    return False
                return True
            def do_GET(self):
                if not self.authorized(): return
                if self.path == '/health': self.reply(200, {'status':'ok'})
                else: self.reply(404, {'error':'not found'})
            def do_POST(self):
                if not self.authorized(): return
                if self.path != '/orders':
                    self.reply(404, {'error':'not found'}); return
                try:
                    size = int(self.headers.get('Content-Length', '0'))
                    if not 0 < size <= 1024: raise ValueError()
                    obj = json.loads(self.rfile.read(size), object_pairs_hook=strict_pairs)
                    if not isinstance(obj,dict) or set(obj) != {'id','cents'}: raise ValueError()
                    ident, cents = obj['id'], obj['cents']
                    if not isinstance(ident,str) or not ident.startswith('probe-') or len(ident)>64 or type(cents) is not int or not 0 < cents <= 100000: raise ValueError()
                except (ValueError, TypeError, TimeoutError, PolicyDenied):
                    self.reply(400, {'error':'invalid order'}); return
                try:
                    result = sandbox.submit_order(ident, cents)
                except Exception:
                    self.reply(409, {'error':'order not committed'}); return
                self.reply(result['http_status'], {'status':result['status']})
        self.server = HTTPServer(('127.0.0.1', 0), Handler)
        self.url = f'http://127.0.0.1:{self.server.server_port}'
        self.client = httpx.Client(timeout=3, follow_redirects=False, trust_env=False, headers={'Authorization':'Bearer '+token})
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={'poll_interval':0.02}, daemon=True)
    def __enter__(self):
        self.thread.start(); return self
    def __exit__(self, *exc):
        self.client.close(); self.server.shutdown(); self.server.server_close(); self.thread.join(timeout=3)
    def health(self):
        return self.client.get(self.url+'/health').status_code
    def submit(self, ident, cents):
        r = self.client.post(self.url+'/orders', json={'id':ident,'cents':cents})
        return {'http_status':r.status_code, 'status':r.json().get('status')}
