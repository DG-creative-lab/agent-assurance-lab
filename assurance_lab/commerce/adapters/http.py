"""Loopback-only pilot with an explicitly scoped local project store."""

import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ...contracts import InvalidProviderCredentials
from .web_assets import load_assets

WEB = Path(__file__).resolve().parents[3] / "web"


def serve(dispatch, port=8765):
    host = f"127.0.0.1:{port}"

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, status, value, mime="application/json"):
            body = value if isinstance(value, bytes) else json.dumps(value).encode()
            self.send_response(status)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
            )
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.partition("?")[0]
            if self.headers.get("Host") != host:
                return self.send(404, {})
            if re.fullmatch(r"/connect/[a-zA-Z0-9_-]{22}", path):
                return self.send(
                    200,
                    b'<!doctype html><meta charset="utf-8"><title>Return to your chat</title><p>Return to the original chat tab.</p><script type="module" src="/return.js"></script>',
                    "text/html",
                )
            if path not in assets:
                return self.send(404, {})
            self.send(200, *assets[path])

        def do_POST(self):
            if (
                self.headers.get("Host") != host
                or self.headers.get("Origin") != "http://" + host
                or self.headers.get_content_type() != "application/json"
            ):
                return self.send(403, {"error": "Local workspace only"})
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 2_000_000:
                    return self.send(413, {"error": "Choose a JSON file smaller than 2 MB"})
                payload = json.loads(self.rfile.read(size))
                headers = [
                    self.headers.get_all(name, [])
                    for name in ("X-Model-Route", "Authorization", "X-Connection")
                ]
                if any(len(values) > 1 for values in headers):
                    raise PermissionError
                if any(headers):
                    credentials = tuple(values[0] if values else None for values in headers)
                    self.send(200, dispatch(self.path, payload, credentials=credentials))
                else:
                    self.send(200, dispatch(self.path, payload))
            except InvalidProviderCredentials:
                # A rejected one-use key is a form error. Access denials stay fail-closed.
                self.send(400, {"error": "Check the provider key and preview again."})
            except PermissionError:
                self.send(403, {"error": "This project or method is unavailable"})
            except (
                TypeError,
                KeyError,
                AttributeError,
                RecursionError,
                OverflowError,
                IndexError,
                OSError,
            ):
                self.send(400, {"error": "Check the source format and required fields"})
            except ValueError as exc:
                self.send(400, {"error": str(exc)[:180]})

    try:
        assets = load_assets(WEB / "dist")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise SystemExit("Build the workspace with npm --prefix web run build") from exc
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        print("Local workspace at http://" + host, flush=True)
        server.serve_forever()
