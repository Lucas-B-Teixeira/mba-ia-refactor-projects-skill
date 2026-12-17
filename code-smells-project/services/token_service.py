"""Geração e validação de tokens assinados com expiração."""
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from errors import UnauthorizedError

SALT = "token-acesso"


class TokenService:
    def __init__(self, secret_key, ttl_seconds):
        self._serializer = URLSafeTimedSerializer(secret_key, salt=SALT)
        self._ttl_seconds = ttl_seconds

    def gerar(self, usuario_id, tipo):
        return self._serializer.dumps({"id": usuario_id, "tipo": tipo})

    def validar(self, token):
        try:
            return self._serializer.loads(token, max_age=self._ttl_seconds)
        except SignatureExpired:
            raise UnauthorizedError("Token expirado")
        except BadSignature:
            raise UnauthorizedError("Token inválido")
