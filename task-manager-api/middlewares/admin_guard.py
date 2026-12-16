import hmac
from functools import wraps

from flask import current_app, request

from config.constants import ADMIN_KEY_HEADER, ADMIN_REQUIRED_MESSAGE
from errors import ForbiddenError


def has_admin_access():
    """True quando ADMIN_API_KEY está configurada e a requisição envia a mesma chave no header."""
    configured_key = current_app.config.get('ADMIN_API_KEY', '')
    provided_key = request.headers.get(ADMIN_KEY_HEADER, '')
    return bool(configured_key) and hmac.compare_digest(provided_key, configured_key)


def require_admin(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not has_admin_access():
            raise ForbiddenError(ADMIN_REQUIRED_MESSAGE)
        return view(*args, **kwargs)
    return wrapper
