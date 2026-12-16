import logging
import sqlite3

from config.constants import VERSAO_API
from errors import ForbiddenError

logger = logging.getLogger(__name__)


class SistemaController:
    """Index, health check e operações administrativas."""

    def __init__(self, produto_model, usuario_model, pedido_model, reset_db):
        self.produto_model = produto_model
        self.usuario_model = usuario_model
        self.pedido_model = pedido_model
        self.reset_db = reset_db

    def index(self):
        return {
            "mensagem": "Bem-vindo à API da Loja",
            "versao": VERSAO_API,
            "endpoints": {
                "produtos": "/produtos",
                "usuarios": "/usuarios",
                "pedidos": "/pedidos",
                "login": "/login",
                "relatorios": "/relatorios/vendas",
                "health": "/health",
            },
        }, 200

    def health(self):
        try:
            contagens = {
                "produtos": self.produto_model.contar(),
                "usuarios": self.usuario_model.contar(),
                "pedidos": self.pedido_model.contar(),
            }
        except sqlite3.Error:
            logger.exception("Health check falhou")
            return {"status": "erro", "detalhes": "Banco de dados indisponível"}, 500
        return {
            "status": "ok",
            "database": "connected",
            "counts": contagens,
            "versao": VERSAO_API,
        }, 200

    def resetar_banco(self):
        self.reset_db()
        logger.warning("Banco de dados resetado via endpoint administrativo")
        return {"mensagem": "Banco de dados resetado", "sucesso": True}, 200

    def executar_query(self):
        # A execução de SQL arbitrário recebido do cliente foi removida por segurança.
        raise ForbiddenError("Execução de SQL arbitrário desabilitada")
