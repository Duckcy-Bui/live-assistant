#!/usr/bin/env python3
"""Máy chủ tĩnh cho prototype trang Live Assistant. Chỉ nghe ở 127.0.0.1.

Chạy:  python3 web/serve.py [--port 8770]
Phục vụ thư mục web/ ở "/", và ảnh mẫu tests/fixtures/ ở "/fixtures/" (chỉ đọc, cho chế độ nguồn giả).
"""
import argparse
import http.server
import os
import posixpath
import urllib.parse

WEB = os.path.dirname(os.path.abspath(__file__))
FIXTURES = os.path.join(os.path.dirname(WEB), "tests", "fixtures")
HOST = "127.0.0.1"


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WEB, **kwargs)

    def translate_path(self, path):
        duong = posixpath.normpath(urllib.parse.unquote(urllib.parse.urlsplit(path).path))
        if duong == "/fixtures" or duong.startswith("/fixtures/"):
            ten = duong[len("/fixtures/"):]
            if not ten or "/" in ten or ten.startswith("."):
                return os.path.join(FIXTURES, "__khong_co__")
            return os.path.join(FIXTURES, ten)
        return super().translate_path(path)

    def list_directory(self, path):
        self.send_error(404)
        return None

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8770)
    args = ap.parse_args()
    Handler.extensions_map = {**Handler.extensions_map, ".js": "text/javascript", ".mjs": "text/javascript"}
    srv = http.server.ThreadingHTTPServer((HOST, args.port), Handler)
    print(f"Live Assistant prototype: http://{HOST}:{args.port}/", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
