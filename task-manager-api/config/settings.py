"""Configuração lida de variáveis de ambiente (e do arquivo .env, se existir)."""
import os
import secrets
from dataclasses import dataclass

from dotenv import load_dotenv

DEFAULT_DATABASE_URL = 'sqlite:///tasks.db'
DEFAULT_HOST = '127.0.0.1'
DEFAULT_PORT = 5000
DEFAULT_TOKEN_TTL_SECONDS = 3600
DEFAULT_SMTP_PORT = 587
SECRET_KEY_BYTES = 32


def _read_bool(name, default=False):
    return os.environ.get(name, str(default)).strip().lower() in ('1', 'true', 'yes')


@dataclass(frozen=True)
class Settings:
    secret_key: str
    token_ttl_seconds: int
    database_url: str
    debug: bool
    host: str
    port: int
    log_level: str
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_password: str

    @classmethod
    def from_env(cls):
        load_dotenv()
        return cls(
            # Sem SECRET_KEY no ambiente, gera uma chave aleatória no boot (tokens expiram ao reiniciar).
            secret_key=os.environ.get('SECRET_KEY') or secrets.token_hex(SECRET_KEY_BYTES),
            token_ttl_seconds=int(os.environ.get('TOKEN_TTL_SECONDS', DEFAULT_TOKEN_TTL_SECONDS)),
            database_url=os.environ.get('DATABASE_URL', DEFAULT_DATABASE_URL),
            debug=_read_bool('DEBUG'),
            host=os.environ.get('HOST', DEFAULT_HOST),
            port=int(os.environ.get('PORT', DEFAULT_PORT)),
            log_level=os.environ.get('LOG_LEVEL', 'INFO').upper(),
            smtp_host=os.environ.get('SMTP_HOST', ''),
            smtp_port=int(os.environ.get('SMTP_PORT', DEFAULT_SMTP_PORT)),
            smtp_user=os.environ.get('SMTP_USER', ''),
            smtp_password=os.environ.get('SMTP_PASSWORD', ''),
        )
