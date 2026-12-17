import logging

from errors import ForbiddenError, UnauthorizedError, ValidationError
from models.user import User

logger = logging.getLogger(__name__)

INVALID_CREDENTIALS = 'Credenciais inválidas'


class AuthController:
    def __init__(self, token_service):
        self._token_service = token_service

    def login(self, data):
        if not data or not isinstance(data, dict):
            raise ValidationError('Dados inválidos')

        email = data.get('email')
        password = data.get('password')
        if not email or not password:
            raise ValidationError('Email e senha são obrigatórios')
        if not isinstance(email, str) or not isinstance(password, str):
            raise ValidationError('Dados inválidos')

        user = User.find_by_email(email)
        if not user or not user.check_password(password):
            raise UnauthorizedError(INVALID_CREDENTIALS)
        if not user.active:
            raise ForbiddenError('Usuário inativo')

        if user.needs_password_upgrade():
            user.upgrade_password(password)
            logger.info('Hash de senha do usuário %s atualizado para o formato atual', user.id)

        return {
            'message': 'Login realizado com sucesso',
            'user': user.to_dict(),
            'token': self._token_service.issue(user.id, user.role),
        }
