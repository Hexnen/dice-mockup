"""Local server for the face-fitting tool.

Serves the dice-mockup module root and exposes POST /bake: writes data/polygons.json
from the request body, then re-renders the per-face textures (build_faces.py). After a
bake, reload the world in Foundry to see the updated outlines.

    python tools/serve.py        # -> http://localhost:8778/tools/fit/index.html
"""
import json
import re
import subprocess
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MOD = Path(__file__).resolve().parents[1]
DATA = MOD / "data" / "polygons.json"
PORT = 8778
HOSTS = {f"localhost:{PORT}", f"127.0.0.1:{PORT}"}
DIE_KEY = re.compile(r"^d\d{1,3}$")


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1


def validate(cfg):
    """Shape check before anything touches disk: die keys become texture file names
    (no path traversal), faces bounds the number of files written, and a bad payload must
    not overwrite the good data/polygons.json."""
    if not isinstance(cfg, dict) or not isinstance(cfg.get("dice"), dict) or not cfg["dice"]:
        raise ValueError("payload must be an object with a non-empty 'dice' object")
    cell = cfg.get("cell", 400)
    if not isinstance(cell, int) or isinstance(cell, bool) or not 16 <= cell <= 4096:
        raise ValueError("cell must be an integer 16..4096")
    for die, spec in cfg["dice"].items():
        if not DIE_KEY.match(die) or not isinstance(spec, dict):
            raise ValueError(f"bad die entry {die!r}")
        faces = spec.get("faces")
        if not isinstance(faces, int) or isinstance(faces, bool) or not 1 <= faces <= 100:
            raise ValueError(f"{die}: faces must be an integer 1..100")
        poly = spec.get("polygon")
        if poly is not None and not (isinstance(poly, list) and len(poly) >= 3 and all(
                isinstance(p, list) and len(p) == 2 and _num(p[0]) and _num(p[1]) for p in poly)):
            raise ValueError(f"{die}: polygon must be null or a list of >=3 [x,y] pairs in [0,1]")


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(MOD), **k)

    def log_message(self, *a):
        pass

    def do_POST(self):
        if self.path.rstrip("/") != "/bake":
            self.send_error(404)
            return
        # DNS rebinding: a remote page re-pointed at 127.0.0.1 is same-origin to the browser,
        # but its requests still carry the attacker's host name
        if self.headers.get("Host", "") not in HOSTS:
            self.send_error(403)
            return
        # only the fit tool's JSON POST: a cross-site "simple" (text/plain) POST from any web
        # page would otherwise overwrite data/polygons.json and re-bake without a CORS preflight
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            self.send_error(415)
            return
        try:
            n = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(n) or b"{}")
            validate(payload)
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
