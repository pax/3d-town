#!/usr/bin/env python3
"""Serve a second 3d-town site from ready files (docs/deploy.md, "A second site"). Python 3.12 standard library only.

    serve_site.py <data folder> [port]

The folder holds www/ (the built viewer and the monument pages), towns/ (the releases and index.json) and site/ (site.json and extra/ of
this site). A rebuild replaces www/ and never touches site/. The headers follow scripts/htaccess.template, but only an address with a hash or ?v= is kept for ever."""
import gzip
import os
import sys
from email.utils import formatdate
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".glb": "model/gltf-binary",
         ".svg": "image/svg+xml", ".webp": "image/webp", ".avif": "image/avif", ".jpg": "image/jpeg", ".png": "image/png", ".woff2": "font/woff2",
         ".txt": "text/plain; charset=utf-8"}
ZIP = {".html", ".js", ".css", ".json", ".glb", ".svg", ".txt"}
ROOT = Path()


@lru_cache(maxsize=256)
def packed(path, mtime_ns):
    return gzip.compress(Path(path).read_bytes(), 5)


def locate(url_path):
    """The file of an address, "/" for a folder without its slash, or None. Nothing outside the three folders, no hidden file, no listing."""
    parts = [p for p in unquote(url_path).split("/") if p]
    if any(p.startswith(".") or "\\" in p or "\0" in p for p in parts):
        return None
    base = "site" if parts[:1] == ["extra"] or parts == ["site.json"] else "." if parts[:1] == ["towns"] else "www"
    f = ROOT.joinpath(base, *parts)
    if f.is_dir():
        if not (f / "index.html").is_file():
            return None
        if not url_path.endswith("/"):
            return "/"
        f = f / "index.html"
    return f if f.is_file() else None


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 60

    def do_GET(self):
        url = urlsplit(self.path)
        f = locate(url.path)
        if f is None:
            return self.empty(404)
        if f == "/":
            # one leading slash: "//host/" would send the visitor to another site
            return self.empty(301, Location="/" + url.path.strip("/") + "/")
        ext, st = f.suffix.lower(), f.stat()
        forever = url.path.startswith("/assets/") or (url.path.startswith("/towns/") and "v=" in url.query and f.name != "manifest.json")      # a hash or ?v=<built>
        head = {"Cache-Control": "public, max-age=31536000, immutable" if forever else "no-cache",
                "Last-Modified": formatdate(st.st_mtime, usegmt=True), "Vary": "Accept-Encoding"}
        zipped = ext in ZIP and st.st_size > 1000 and "gzip" in self.headers.get("Accept-Encoding", "")
        head["ETag"] = f'"{st.st_mtime_ns:x}-{st.st_size:x}{"-gz" if zipped else ""}"'
        if head["ETag"] in self.headers.get("If-None-Match", ""):
            return self.empty(304, **head)
        body = packed(str(f), st.st_mtime_ns) if zipped else f.read_bytes()
        if zipped:
            head["Content-Encoding"] = "gzip"
        self.reply(200, body, {"Content-Type": TYPES.get(ext, "application/octet-stream"), **head})

    do_HEAD = do_GET

    def empty(self, code, **head):
        self.reply(code, b"", {k.replace("_", "-"): v for k, v in head.items()})

    def reply(self, code, body, head):
        self.send_response(code)
        for k, v in head.items():
            self.send_header(k, v)
        if code != 304:
            self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def log_request(self, code="-", size="-"):
        pass      # errors only


if __name__ == "__main__":
    ROOT = Path(os.path.expanduser(sys.argv[1])).resolve()
    for need in ("www/index.html", "towns/index.json", "site/site.json"):
        if not (ROOT / need).is_file():
            sys.exit(f"{ROOT / need} is missing")
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8093
    ThreadingHTTPServer.daemon_threads = True
    print(f"3d-town: {ROOT} on port {port}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
