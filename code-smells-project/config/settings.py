import os
import secrets


def _env_bool(nome, padrao="false"):
    return os.environ.get(nome, padrao).strip().lower() == "true"


class Settings:
    """Configuração lida do ambiente. Nenhum segredo real fica no código."""

    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    DEBUG = _env_bool("DEBUG")
    HOST = os.environ.get("HOST", "127.0.0.1")
    PORT = int(os.environ.get("PORT", "5000"))
    DB_PATH = os.environ.get("DB_PATH", "loja.db")
    # Chave exigida no header X-Admin-Key. Vazia = rotas administrativas desabilitadas.
    ADMIN_API_KEY = os.environ.get("ADMIN_API_KEY", "")
