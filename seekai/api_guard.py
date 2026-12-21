"""Access and resource limits for the anonymous-session HTTP API."""

import ipaddress
import secrets
import threading
import time
from collections import deque
from urllib.parse import urlsplit

from starlette.datastructures import Headers
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse


class RequestGuard:
    def __init__(self, app, *, api_key: str, upload_bytes: int, concurrent_limit: int = 4,
                 allowed_origins: tuple[str, ...] = ()):
        self.app = app
        self.api_key = api_key
        self.upload_bytes = upload_bytes
        self.concurrent_limit = concurrent_limit
        self.allowed_origins = frozenset(allowed_origins)
        self._lock = threading.Lock()
        self._requests = {}
        self._active = 0

    @staticmethod
    def _loopback(host: str) -> bool:
        try:
            return ipaddress.ip_address(host).is_loopback
        except ValueError:
            return False

    def _admit(self, host: str, kind: str, heavy: bool) -> bool:
        # The global budgets also bound the number of client buckets in memory.
        limits = {"all": (120, 600), "query": (12, 60), "upload": (8, 24), "session": (30, 120)}
        now = time.monotonic()
        with self._lock:
            for key, requests in list(self._requests.items()):
                while requests and requests[0] <= now - 60:
                    requests.popleft()
                if not requests:
                    del self._requests[key]
            keys = [("all", host, limits["all"][0]), ("all", None, limits["all"][1])]
            if kind != "all":
                keys += [(kind, host, limits[kind][0]), (kind, None, limits[kind][1])]
            if heavy and self._active >= self.concurrent_limit:
                return False
            if any(len(self._requests.get((route, client), ())) >= limit for route, client, limit in keys):
                return False
            for route, client, _ in keys:
                self._requests.setdefault((route, client), deque()).append(now)
            if heavy:
                self._active += 1
            return True

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] == "OPTIONS":
            await self.app(scope, receive, send)
            return

        host = (scope.get("client") or ("", 0))[0]
        headers = Headers(scope=scope)
        request_host = headers.get("host", "")
        if self.api_key:
            supplied = headers.get("x-api-key", "")
            if not secrets.compare_digest(supplied.encode(), self.api_key.encode()):
                await JSONResponse({"detail": "A valid API key is required."}, 401)(scope, receive, send)
                return
        else:
            try:
                hostname = urlsplit(f"//{request_host}").hostname or ""
            except ValueError:
                hostname = ""
            if not self._loopback(host) or (hostname != "localhost" and not self._loopback(hostname)):
                await JSONResponse({"detail": "Remote API access requires SEEKAI_API_KEY."}, 403)(scope, receive, send)
                return

        origin = headers.get("origin")
        same_origin = f"{scope.get('scheme', 'http')}://{request_host}"
        if origin and origin != same_origin and origin not in self.allowed_origins:
            await JSONResponse({"detail": "Request origin is not allowed."}, 403)(scope, receive, send)
            return

        path, method = scope["path"].rstrip("/"), scope["method"]
        kind = "all"
        if method == "POST":
            if path.endswith("/documents"):
                kind = "upload"
            elif path.endswith(("/query", "/query/stream")):
                kind = "query"
            elif path == "/sessions":
                kind = "session"
        heavy = kind in {"upload", "query"}
        body_limit = self.upload_bytes + 64 * 1024 if kind == "upload" else 128 * 1024
        try:
            length = int(headers.get("content-length", "0"))
        except ValueError:
            await JSONResponse({"detail": "Invalid Content-Length."}, 400)(scope, receive, send)
            return
        if length < 0 or length > body_limit:
            await JSONResponse({"detail": "Request body is too large."}, 413)(scope, receive, send)
            return
        if not self._admit(host, kind, heavy):
            await JSONResponse({"detail": "Too many requests. Try again shortly."}, 429,
                               headers={"Retry-After": "60"})(scope, receive, send)
            return

        received = 0

        async def limited_receive():
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > body_limit:
                raise HTTPException(413, "Request body is too large.")
            return message

        try:
            await self.app(scope, limited_receive, send)
        finally:
            if heavy:
                with self._lock:
                    self._active -= 1
