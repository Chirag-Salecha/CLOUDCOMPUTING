"""Minimal OTLP/HTTP JSON receiver. No authentication: use on a trusted network only."""
import argparse, gzip, json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "live_traces.jsonl"

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        size = int(self.headers.get("Content-Length", 0))
        if self.path != "/v1/traces" or not 0 < size <= 10_000_000:
            return self.send_error(400)
        try:
            body = self.rfile.read(size)
            if self.headers.get("Content-Encoding") == "gzip":
                body = gzip.decompress(body)
            doc = json.loads(body)
        except (OSError, ValueError):
            return self.send_error(400, "Expected OTLP JSON")
        with OUT.open("a", encoding="utf-8") as f:
            f.write(json.dumps(doc, separators=(",", ":")) + "\n")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b"{}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=4319)
    args = ap.parse_args()
    print(f"Writing traces received on {args.host}:{args.port} to {OUT}")
    HTTPServer((args.host, args.port), Handler).serve_forever()
