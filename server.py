import os, json
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "api"))
from analyze import analyze

class H(SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path.rstrip("/") == "/api/analyze":
            length = int(self.headers.get("Content-Length", 0))
            try:
                data = json.loads(self.rfile.read(length) or b"{}")
                if not (data.get("keyword") or "").strip():
                    raise ValueError("Pehle main keyword likho.")
                result, code = analyze(data), 200
            except Exception as e:
                result, code = {"error": str(e)}, 400
            body = json.dumps(result).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.end_headers(); self.wfile.write(body)
        else:
            self.send_error(404)
    def log_message(self, *a):
        pass

if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    port = int(os.environ.get("PORT", "8000"))
    ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
