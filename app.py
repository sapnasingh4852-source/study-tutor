"""Tutor chatbot web app.

    python app.py            # http://localhost:8000

GET  /        chat page
GET  /health  chunk count
POST /chat    {"message": "..."} -> {"answer": ..., "sources": [...]}
"""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from rag import ask, load_chunks

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "web" / "index.html"
PORT = int(os.getenv("PORT", "8000"))


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json(self, status, payload):
        self._send(status, json.dumps(payload), "application/json")

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, INDEX.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/health":
            self._json(200, {"ok": True, "chunks": len(load_chunks())})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/chat":
            return self._json(404, {"error": "not found"})

        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length) or b"{}")
            message = (payload.get("message") or "").strip()
        except (ValueError, json.JSONDecodeError):
            return self._json(400, {"error": "invalid JSON"})

        if not message:
            return self._json(400, {"error": "message is required"})

        try:
            result = ask(message)
        except RuntimeError as exc:
            return self._json(500, {"error": str(exc)})
        except Exception as exc:  # surface API errors to the chat window
            return self._json(502, {"error": f"generation failed: {exc}"})

        self._json(200, {
            "answer": result["answer"],
            "sources": result["sources"],
        })

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"Tutor running on http://localhost:{PORT} ({len(load_chunks())} chunks)")
    server.serve_forever()