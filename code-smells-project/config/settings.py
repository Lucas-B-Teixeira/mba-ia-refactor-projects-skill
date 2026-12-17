"""Configuração lida do ambiente. Segredos não têm valor padrão real."""
import os
import secrets


def _as_bool(value):
    return str(value).strip().lower() in ("1", "true", "yes", "on")


class Settings:
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    DEBUG = _as_bool(os.environ.get("DEBUG", "false"))
    HOST = os.environ.get("HOST", "127.0.0.1")
    PORT = int(os.environ.get("PORT", "5000"))
    DB_PATH = os.environ.get("DB_PATH", "loja.db")
    TOKEN_TTL_SECONDS = int(os.environ.get("TOKEN_TTL_SECONDS", "3600"))
    ADMIN_ENABLED = _as_bool(os.environ.get("ADMIN_ENABLED", "false"))
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
