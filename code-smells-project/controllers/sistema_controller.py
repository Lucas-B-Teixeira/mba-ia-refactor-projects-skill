import logging

from config.constants import APP_VERSION
from errors import ForbiddenError, GoneError

logger = logging.getLogger(__name__)


class SistemaController:
    def __init__(self, produto_model, usuario_model, pedido_model, transaction, admin_enabled):
        self._produtos = produto_model
        self._usuarios = usuario_model
        self._pedidos = pedido_model
        self._transaction = transaction
        self._admin_enabled = admin_enabled

    def index(self):
        return {
            "mensagem": "Bem-vindo à API da Loja",
            "versao": APP_VERSION,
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
                "produtos": self._produtos.contar(),
                "usuarios": self._usuarios.contar(),
                "pedidos": self._pedidos.contar(),
            }
        except Exception:
            logger.exception("Health check falhou")
            return {"status": "erro", "detalhes": "Banco de dados indisponível"}, 500
        return {"status": "ok", "database": "connected", "counts": contagens, "versao": APP_VERSION}, 200

    def resetar_banco(self):
        if not self._admin_enabled:
            raise ForbiddenError("Endpoint administrativo desabilitado")
        with self._transaction():
            self._pedidos.apagar_todos()
            self._produtos.apagar_todos()
            self._usuarios.apagar_todos()
        logger.warning("Banco de dados resetado")
        return {"mensagem": "Banco de dados resetado", "sucesso": True}, 200

    def executar_query(self):
        raise GoneError("Execução de SQL arbitrário foi removida")
