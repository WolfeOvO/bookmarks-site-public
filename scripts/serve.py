#!/usr/bin/env python3
"""Static server for the built site with the same /api/github proxy nginx provides.

Mimics nginx: try_files $uri $uri/ =404 with directory indexes, plus a reverse proxy
to the local gh-cache-proxy so card expansion can be tested without deploying.
"""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse
import sys, urllib.request, urllib.error

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else '/srv/bookmarks/mkdocs/site').resolve()
PORT = int(sys.argv[2] if len(sys.argv) > 2 else 4180)
PREFIX = (sys.argv[3] if len(sys.argv) > 3 else '').rstrip('/')
UPSTREAM = 'http://127.0.0.1:18932'

CTYPES = {
    '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
    '.mjs': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
    '.json': 'application/json; charset=utf-8', '.svg': 'image/svg+xml',
    '.ico': 'image/x-icon', '.png': 'image/png', '.webp': 'image/webp',
    '.woff2': 'font/woff2', '.xml': 'application/xml; charset=utf-8',
    '.txt': 'text/plain; charset=utf-8', '.map': 'application/json; charset=utf-8',
}


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    server_version = 'bmk-serve/1.0'

    def log_message(self, fmt, *args):
        pass

    def _send(self, status, body, ctype, extra=None):
        self.send_response(status)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _proxy(self):
        url = UPSTREAM + self.path[len('/api/github'):]
        try:
            req = urllib.request.Request(url, headers={'Accept': self.headers.get('Accept', 'application/json')})
            with urllib.request.urlopen(req, timeout=25) as upstream:
                body = upstream.read()
                self._send(upstream.status, body, upstream.headers.get('Content-Type', 'application/json'),
                           {'Cache-Control': 'no-store'})
        except urllib.error.HTTPError as e:
            body = e.read()
            self._send(e.code, body, e.headers.get('Content-Type', 'application/json'))
        except Exception as e:
            self._send(502, str(e).encode(), 'text/plain; charset=utf-8')

    def do_GET(self):
        if self.path.startswith('/api/github'):
            self._proxy()
            return
        path = urlparse(self.path).path
        if PREFIX:
            if not path.startswith(PREFIX + '/'):
                self._send(404, b'outside preview prefix', 'text/plain; charset=utf-8')
                return
            path = path[len(PREFIX):] or '/'
        rel = path.lstrip('/')
        target = None
        cand = ROOT / rel
        if cand.is_dir() and (cand / 'index.html').is_file():
            target = cand / 'index.html'
        if target is None and cand.is_file():
            target = cand
        if target is None and (ROOT / (rel + '.html')).is_file():
            target = ROOT / (rel + '.html')
        if target is None:
            last = rel.rsplit('/', 1)[-1]
            if '.' in last:
                self._send(404, b'', 'text/plain')
            else:
                body = (ROOT / '404.html').read_bytes() if (ROOT / '404.html').is_file() else b'not found'
                self._send(404, body, CTYPES['.html'])
            return
        body = target.read_bytes()
        self._send(200, body, CTYPES.get(target.suffix.lower(), 'application/octet-stream'))

    def do_HEAD(self):
        self.do_GET()


if __name__ == '__main__':
    print(f'serving {ROOT} on http://127.0.0.1:{PORT} (proxy /api/github -> {UPSTREAM})', flush=True)
    ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
