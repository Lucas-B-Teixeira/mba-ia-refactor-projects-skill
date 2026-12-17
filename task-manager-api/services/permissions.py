"""Regras de autorização sobre o usuário autenticado (dict com user_id e role)."""
from config.constants import ROLE_ADMIN
from errors import ForbiddenError, UnauthorizedError

ADMIN_ONLY_MESSAGE = 'Acesso restrito a administradores'
FORBIDDEN_MESSAGE = 'Acesso negado'


def is_admin(current_user):
    return bool(current_user) and current_user['role'] == ROLE_ADMIN


def ensure_admin(current_user):
    if not current_user:
        raise UnauthorizedError('Token ausente')
    if not is_admin(current_user):
        raise ForbiddenError(ADMIN_ONLY_MESSAGE)


def ensure_self_or_admin(current_user, user_id):
    if not current_user:
        raise UnauthorizedError('Token ausente')
    if not is_admin(current_user) and current_user['user_id'] != user_id:
        raise ForbiddenError(FORBIDDEN_MESSAGE)
