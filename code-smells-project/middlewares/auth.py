"""Autenticação por token Bearer e guardas de papel."""
from functools import wraps

from flask import g, request

from config.constants import TIPO_ADMIN
from errors import ForbiddenError, UnauthorizedError

PREFIXO_BEARER = "Bearer "


class AuthMiddleware:
    def __init__(self, token_service):
        self._tokens = token_service

    def _identificar(self):
        cabecalho = request.headers.get("Authorization", "")
        if not cabecalho.startswith(PREFIXO_BEARER):
            raise UnauthorizedError("Token ausente")
        g.current_user = self._tokens.validar(cabecalho[len(PREFIXO_BEARER):])

    def require_auth(self, view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            self._identificar()
            return view(*args, **kwargs)
        return wrapper

    def require_admin(self, view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            self._identificar()
            if g.current_user["tipo"] != TIPO_ADMIN:
                raise ForbiddenError("Acesso restrito a administradores")
            return view(*args, **kwargs)
        return wrapper

    def require_self_or_admin(self, param):
        """Libera o próprio usuário (id na URL em `param`) ou um admin."""
        def decorator(view):
            @wraps(view)
            def wrapper(*args, **kwargs):
                self._identificar()
                usuario = g.current_user
                if usuario["tipo"] != TIPO_ADMIN and usuario["id"] != kwargs[param]:
                    raise ForbiddenError("Acesso negado")
                return view(*args, **kwargs)
            return wrapper
        return decorator
