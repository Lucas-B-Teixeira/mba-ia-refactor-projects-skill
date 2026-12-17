"""Guardas de autenticação e de papel admin."""
from functools import wraps

from flask import g, request

from config.constants import AUTH_HEADER_PREFIX
from services.permissions import ensure_admin
from errors import UnauthorizedError


class AuthMiddleware:
    def __init__(self, token_service):
        self._token_service = token_service

    def _extract_token(self):
        header = request.headers.get('Authorization', '')
        if not header.startswith(AUTH_HEADER_PREFIX):
            return None
        return header[len(AUTH_HEADER_PREFIX):]

    def _authenticate(self, required):
        token = self._extract_token()
        if token is None:
            if required:
                raise UnauthorizedError('Token ausente')
            g.current_user = None
            return
        g.current_user = self._token_service.verify(token)

    def require_auth(self, view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            self._authenticate(required=True)
            return view(*args, **kwargs)
        return wrapper

    def optional_auth(self, view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            self._authenticate(required=False)
            return view(*args, **kwargs)
        return wrapper

    def require_admin(self, view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            self._authenticate(required=True)
            ensure_admin(g.current_user)
            return view(*args, **kwargs)
        return wrapper
