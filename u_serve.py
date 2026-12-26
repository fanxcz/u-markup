#!/usr/bin/env python3
"""Local U preview server: streams a tiny boot document, stores no HTML files."""

import argparse
import http.server
from pathlib import Path
from urllib.parse import urlsplit

BASE = Path(__file__).resolve().parent
BOOT = b'''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>U Markup</title><script src="/u_runtime.js" defer></script>'''


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path in ("/", "/index"):
            data, mime = BOOT, "text/html; charset=utf-8"
        elif path in ("/u_runtime.js", "/site.ast.json"):
            target = BASE / path.lstrip("/")
            if not target.is_file():
                self.send_error(404, "Build the AST first: python u_parser.py site.u")
                return
            data = target.read_bytes()
            mime = "application/javascript; charset=utf-8" if path.endswith(".js") else "application/json; charset=utf-8"
        else:
            self.send_error(404, "Not found")
            return
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; connect-src 'self'; style-src 'unsafe-inline'; img-src 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)


def main():
    cli = argparse.ArgumentParser(description="Preview compiled U markup in a browser")
    cli.add_argument("--port", type=int, default=8000)
    args = cli.parse_args()
    with http.server.ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"U preview: http://127.0.0.1:{args.port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
