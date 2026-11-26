"""Zero-dependency (besides PyYAML) request-desk portal.  python portal/server.py  ->  http://localhost:8080"""
import json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from engine import core

HERE = Path(__file__).parent

class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            return self._send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        if self.path == "/api/catalog": return self._send(200, core.load())
        if self.path == "/api/verify":
            ok, msg = core.verify_ledger(); return self._send(200, {"ok": ok, "message": msg})
        if self.path == "/api/report": return self._send(200, core.audit_report())
        if self.path == "/api/ledger":
            p = core.LEDGER_PATH
            rows = [json.loads(l) for l in p.read_text().splitlines()] if p.exists() and p.stat().st_size else []
            return self._send(200, rows[-25:][::-1])
        self._send(404, {"error": "not found"})
    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        res = core.evaluate(core.load(), req)
        if self.path == "/api/request": res["ledger"] = core.record(req, res)["hash"]
        elif self.path != "/api/evaluate": return self._send(404, {"error": "not found"})
        self._send(200, res)
    def log_message(self, *a): pass

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    print(f"Approved-Pattern Catalog portal on http://localhost:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
