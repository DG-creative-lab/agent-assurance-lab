"""One-process PKCE for the loopback demo. No credentials in URLs, files or JSON results."""

import base64
import hashlib
import re
import secrets
import threading
import time
from urllib.parse import urlencode

from .live import LiveModel, post, valid


class Connections:
    def __init__(self, port, *, demo, owner=None):
        self.demo = demo
        self.owner = None if demo else owner
        self.origin = f"http://127.0.0.1:{port}"
        self.pending = {}
        self.handles = {}
        self.lock = threading.Lock()

    def _remember(self, store, value, seconds):
        token = secrets.token_urlsafe(32)
        store[token] = (time.monotonic() + seconds, value)

        def expire():
            with self.lock:
                store.pop(token, None)

        timer = threading.Timer(seconds, expire)
        timer.daemon = True
        timer.start()
        return token

    def _get(self, store, token):
        record = store.get(token)
        if not record or record[0] <= time.monotonic():
            raise ValueError("Connection expired. Please reconnect.")
        return record[1]

    def connect(self, action, data):
        if not self.demo or not isinstance(data, dict):
            raise PermissionError
        with self.lock:
            if action == "begin" and not data:
                if len(self.pending) + len(self.handles) >= 16:
                    raise ValueError("Too many open connections.")
                verifier = secrets.token_urlsafe(48)
                state = secrets.token_urlsafe(32)
                channel = secrets.token_urlsafe(16)
                ticket = self._remember(self.pending, (state, verifier), 300)
                digest = hashlib.sha256(verifier.encode()).digest()
                query = urlencode(
                    {
                        "callback_url": self.origin + "/connect/" + channel,
                        "state": state,
                        "limit": "1",
                        "expiration": "1-hour",
                        "code_challenge": base64.urlsafe_b64encode(digest).decode().rstrip("="),
                        "code_challenge_method": "S256",
                    }
                )
                return {
                    "url": "https://openrouter.ai/auth?" + query,
                    "ticket": ticket,
                    "channel": channel,
                }
            if action == "forget" and set(data) == {"token"}:
                for store in (self.handles, self.pending):
                    store.pop(data["token"], None)
                return {}
            if action != "finish" or set(data) != {"ticket", "state", "code"}:
                raise ValueError("Invalid connection request.")
            ticket = data["ticket"]
            state, verifier = self._get(self.pending, ticket)
            if state != data["state"] or not re.fullmatch(r"[A-Za-z0-9._~-]{1,1024}", data["code"]):
                raise ValueError("Authorisation did not match. Please reconnect.")
            self.pending[ticket] = (self.pending[ticket][0], (None, None))
            if not verifier:
                raise ValueError("Already claimed.")
        try:
            result = post(
                "openrouter.ai",
                "/api/v1/auth/keys",
                {"code": data["code"], "code_verifier": verifier, "code_challenge_method": "S256"},
            )
            if not isinstance(result, dict) or not valid(result.get("key"), "openrouter"):
                raise ValueError("OpenRouter could not connect.")
            with self.lock:
                self._get(self.pending, ticket)
                return {"handle": self._remember(self.handles, result["key"], 3600)}
        finally:
            with self.lock:
                self.pending.pop(ticket, None)

    def resolve(self, route, auth, handle):
        if route == "personal" and not self.demo and self.owner and not auth and not handle:
            return LiveModel("openai", self.owner)
        if self.demo and route in ("openai", "openrouter"):
            if handle and not auth and route == "openrouter":
                with self.lock:
                    return LiveModel(route, self._get(self.handles, handle))
            if auth and not handle and auth.startswith("Bearer "):
                return LiveModel(route, auth[7:])
        raise PermissionError("No matching connection")
