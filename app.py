#!/usr/bin/env python3
"""Small Swarm demo app with a shared Redis hit counter."""

import html
import os
import socket
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REDIS_HOST = os.environ.get("REDIS_HOST", "redis")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))
PORT = int(os.environ.get("PORT", "8080"))


def redis_command(*parts):
    """Send one Redis RESP command without requiring third-party packages."""
    chunks = [f"*{len(parts)}\r\n".encode()]
    for part in parts:
        value = str(part).encode()
        chunks.extend((f"${len(value)}\r\n".encode(), value, b"\r\n"))
    with socket.create_connection((REDIS_HOST, REDIS_PORT), timeout=2) as conn:
        conn.sendall(b"".join(chunks))
        response = conn.makefile("rb").readline()
    if not response:
        raise ConnectionError("Redis closed the connection")
    if response.startswith(b"-"):
        raise ConnectionError(response.decode(errors="replace").strip())
    if response.startswith(b":"):
        return int(response[1:].strip())
    return response


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            hits = redis_command("INCR", "lab7:hits")
        except (OSError, ConnectionError, ValueError):
            self.send_error(503, "Redis is temporarily unavailable")
            return

        student = html.escape(os.environ.get("STUDENT_NAME", "STUDENT_NAME"))
        group = html.escape(os.environ.get("STUDENT_GROUP", "STUDENT_GROUP"))
        version = html.escape(os.environ.get("APP_VERSION", "1.0"))
        node = html.escape(os.environ.get("NODE_NAME") or socket.gethostname())
        container = html.escape(socket.gethostname())
        badge = "#e68a00" if version == "2.0" else "#008c95"
        body = f"""<!doctype html>
<html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<link rel="icon" href="data:,"><title>Docker Swarm lab 7</title>
<style>body{{font:16px system-ui,sans-serif;background:#f4f7fa;margin:0;padding:3rem;color:#17212b}}main{{max-width:680px;margin:auto;background:white;padding:2rem;border-radius:14px;box-shadow:0 8px 30px #15223818}}.badge{{background:{badge};color:white;padding:.35rem .7rem;border-radius:20px}}dt{{font-weight:700;margin-top:1rem}}dd{{margin:.25rem 0;overflow-wrap:anywhere}}button{{margin-top:1.5rem;padding:.7rem 1rem}}</style></head>
<body><main><h1>Лабораторна робота 7</h1><p class="badge">Версія {version}</p>
<dl><dt>Студент</dt><dd>{student}</dd><dt>Група</dt><dd>{group}</dd>
<dt>Вузол EC2</dt><dd>{node}</dd><dt>ID контейнера</dt><dd>{container}</dd>
<dt>Спільні звернення (Redis)</dt><dd id="hits">{hits}</dd></dl>
<button onclick="location.reload()">Перевірити балансування</button></main></body></html>""".encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)


if __name__ == "__main__":
    for attempt in range(30):
        try:
            redis_command("PING")
            break
        except (OSError, ConnectionError):
            if attempt == 29:
                raise
            time.sleep(2)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()

