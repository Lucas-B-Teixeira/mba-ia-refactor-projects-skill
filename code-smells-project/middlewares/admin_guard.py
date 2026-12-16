import hmac
from functools import wraps

from flask import current_app, request

from errors import ForbiddenError


def require_admin(view):
    """Exige o header X-Admin-Key igual a ADMIN_API_KEY. Chave vazia desabilita a rota."""

    @wraps(view)
    def wrapper(*args, **kwargs):
        chave_config = current_app.config.get("ADMIN_API_KEY", "")
        chave_enviada = request.headers.get("X-Admin-Key", "")
        if not chave_config or not hmac.compare_digest(chave_config.encode(), chave_enviada.encode()):
            raise ForbiddenError("Acesso administrativo desabilitado ou chave inválida")
        return view(*args, **kwargs)

    return wrapper
