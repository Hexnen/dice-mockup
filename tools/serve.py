"""Local server for the face-fitting tool.

Serves the dice-mockup module root and exposes POST /bake: writes data/polygons.json
from the request body, then re-renders the per-face textures (build_faces.py). After a
bake, reload the world in Foundry to see the updated outlines.

    python tools/serve.py        # -> http://localhost:8778/tools/fit/index.html
"""
import json
import subprocess
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MOD = Path(__file__).resolve().parents[1]
DATA = MOD / "data" / "polygons.json"
PORT = 8778


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(MOD), **k)

    def log_message(self, *a):
        pass

    def do_POST(self):
        if self.path.rstrip("/") != "/bake":
            self.send_error(404)
            return
        # only the fit tool's JSON POST: a cross-site "simple" (text/plain) POST from any web
        # page would otherwise overwrite data/polygons.json and re-bake without a CORS preflight
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            self.send_error(415)
            return
        try:
            n = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(n) or b"{}")
            DATA.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            r = subprocess.run([sys.executable, str(MOD / "tools" / "build_faces.py")],
                               capture_output=True, text=True)
            ok = r.returncode == 0
            body = json.dumps({"ok": ok, "log": (r.stdout + r.stderr).strip()}).encode()
            self.send_response(200 if ok else 500)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:  # noqa
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": False, "error": str(e)}).encode())


if __name__ == "__main__":
    print(f"Serving {MOD}\n  http://localhost:{PORT}/tools/fit/index.html")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
