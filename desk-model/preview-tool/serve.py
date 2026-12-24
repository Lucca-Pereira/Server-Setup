"""Local-only preview server: serves this folder's viewer, the copied app and desk.glb; saves POSTed PNGs into previews/."""
import base64, http.server, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.js': 'text/javascript', '.glb': 'model/gltf-binary'}
    def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def do_GET(self):
        if self.path.startswith('/slow'):  # holds back the load event so that firefox --screenshot waits
            time.sleep(float(self.path.split('=')[1])); self.send_response(204); self.end_headers(); return
        super().do_GET()
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store'); super().end_headers()
    def do_POST(self):
        b = self.rfile.read(int(self.headers['Content-Length']))
        name = os.path.basename(self.path)
        if self.path.startswith('/log'): print('LOG', b.decode()[:1500], flush=True)
        else: open(os.path.join(ROOT, 'previews', name), 'wb').write(base64.b64decode(b.split(b',')[1])); print('saved', name, flush=True)
        self.send_response(204); self.end_headers()
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1])), H).serve_forever()
