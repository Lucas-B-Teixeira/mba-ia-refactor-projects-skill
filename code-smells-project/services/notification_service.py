import logging

from config.constants import STATUS_APROVADO, STATUS_CANCELADO

logger = logging.getLogger(__name__)


class NotificationService:
    """Ponto único de notificações. Hoje só registra em log; troque a implementação aqui."""

    def pedido_criado(self, pedido_id, usuario_id):
        logger.info("Notificação (e-mail): pedido %s criado para o usuário %s", pedido_id, usuario_id)
        logger.info("Notificação (SMS): seu pedido foi recebido")
        logger.info("Notificação (push): novo pedido recebido pelo sistema")

    def status_pedido_alterado(self, pedido_id, novo_status):
        if novo_status == STATUS_APROVADO:
            logger.info("Notificação: pedido %s aprovado, preparar envio", pedido_id)
        elif novo_status == STATUS_CANCELADO:
            logger.info("Notificação: pedido %s cancelado, devolver estoque", pedido_id)
