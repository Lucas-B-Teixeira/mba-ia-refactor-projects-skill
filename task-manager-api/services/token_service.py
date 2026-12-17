"""Emissão e validação de tokens assinados com expiração."""
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from errors import UnauthorizedError

TOKEN_SALT = 'task-manager-auth'


class TokenService:
    def __init__(self, secret_key, ttl_seconds):
        self._serializer = URLSafeTimedSerializer(secret_key, salt=TOKEN_SALT)
        self._ttl_seconds = ttl_seconds

    def issue(self, user_id, role):
        return self._serializer.dumps({'user_id': user_id, 'role': role})

    def verify(self, token):
        try:
            return self._serializer.loads(token, max_age=self._ttl_seconds)
        except SignatureExpired:
            raise UnauthorizedError('Token expirado')
        except BadSignature:
            raise UnauthorizedError('Token inválido')
