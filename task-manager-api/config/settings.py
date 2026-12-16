import os
import secrets

from dotenv import load_dotenv

load_dotenv()


def _read_flag(name, default='false'):
    return os.environ.get(name, default).strip().lower() in ('1', 'true', 'yes')


class Settings:
    """Configuração da aplicação, lida das variáveis de ambiente."""

    SECRET_KEY = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URI', 'sqlite:///tasks.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    DEBUG = _read_flag('DEBUG')
    HOST = os.environ.get('HOST', '127.0.0.1')
    PORT = int(os.environ.get('PORT', '5000'))

    # Vazio = operações administrativas desabilitadas.
    ADMIN_API_KEY = os.environ.get('ADMIN_API_KEY', '')

    SMTP_HOST = os.environ.get('SMTP_HOST', 'smtp.gmail.com')
    SMTP_PORT = int(os.environ.get('SMTP_PORT', '587'))
    SMTP_USER = os.environ.get('SMTP_USER', '')
    SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', '')
