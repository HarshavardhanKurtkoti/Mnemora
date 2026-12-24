"""Authenticate before request body parsing. Workspace identity comes only from server configuration."""
from collections import defaultdict, deque
from contextvars import ContextVar
from math import ceil
from threading import Lock
from time import monotonic
from dataclasses import dataclass
from hashlib import sha256
from secrets import compare_digest

from fastapi import Request

from src.api.utils.response import error_response
from src.config.settings import settings


@dataclass(frozen=True)
class Access:
    workspace: str
    role: str

    @property
    def collection(self) -> str:
        return f"rag_ws_{self.workspace}" if self.workspace else "rag_documents"


_local = Access("", "editor")
_current = ContextVar[Access]("access")


def access() -> Access:
    try:
        return _current.get()
    except LookupError:
        if settings.production or settings.WORKSPACE_KEYS:
            raise RuntimeError("Missing workspace context") from None
        return _local


def resolve(authorization: str) -> Access | None:
    if not settings.WORKSPACE_KEYS:
        return None if settings.production or authorization else _local
    scheme, _, key = authorization.partition(" ")
    if scheme.lower() != "bearer" or not key or len(key) > 256:
        return None
    digest = sha256(key.encode()).hexdigest()
    for entry in settings.WORKSPACE_KEYS:
        if compare_digest(entry.digest, digest):
            return Access(entry.workspace, entry.role)
    return None


class MinuteLimit:
    """One sliding window per configured workspace and resource on this process."""
    def __init__(self):
        self.windows = defaultdict(deque)
        self.lock = Lock()

    def admit(self, workspace, resource, limit):
        with self.lock:
            now = monotonic()
            recent = self.windows[workspace, resource]
            while recent and recent[0] <= now - 60:
                recent.popleft()
            if len(recent) >= limit:
                return max(1, ceil(recent[0] + 60 - now))
            recent.append(now)
            return 0


limits = MinuteLimit()


async def workspace_guard(request: Request, call_next):
    if request.scope["path"] == "/health" and request.method == "GET":
        return await call_next(request)
    if settings.production and not settings.WORKSPACE_KEYS:
        return error_response("Workspace access is not configured", 503)
    headers = request.headers.getlist("authorization")
    identity = resolve(headers[0] if headers else "") if len(headers) <= 1 else None
    if identity is None:
        response = error_response("Workspace key required", 401)
        response.headers["WWW-Authenticate"] = "Bearer"
        return response
    if identity.role == "viewer" and request.method != "GET":
        allowed = {settings.API_V1_STR + route for route in ("/query", "/retrieval/inspect")}
        if request.method != "POST" or request.scope["path"] not in allowed:
            return error_response("Editor access required", 403)
    if request.method == "POST":
        path = request.scope["path"].removeprefix(settings.API_V1_STR).rstrip("/")
        if path in {"/ingest/jobs", "/ingest/file", "/query", "/retrieval/inspect"}:
            upload = path.startswith("/ingest/")
            wait = limits.admit(identity.workspace, "upload" if upload else "query",
                                settings.UPLOAD_LIMIT_PER_MINUTE if upload else settings.QUERY_LIMIT_PER_MINUTE)
            if wait:
                response = error_response(f"Workspace limit reached. Retry in {wait} seconds.", 429)
                response.headers["Retry-After"] = str(wait)
                return response
    token = _current.set(identity)
    try:
        response = await call_next(request)
        response.headers["Cache-Control"] = "private, no-store"
        return response
    finally:
        _current.reset(token)
