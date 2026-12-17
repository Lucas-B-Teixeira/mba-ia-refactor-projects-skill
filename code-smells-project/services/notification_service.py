"""Notificações simuladas. Troque a implementação aqui para integrar um provedor real."""
import logging

logger = logging.getLogger(__name__)


class NotificationService:
    def pedido_criado(self, pedido_id, usuario_id):
        logger.info("E-mail: pedido %s criado para o usuário %s", pedido_id, usuario_id)
        logger.info("SMS: pedido %s recebido", pedido_id)
        logger.info("Push: novo pedido %s recebido pelo sistema", pedido_id)

    def pedido_aprovado(self, pedido_id):
        logger.info("Pedido %s aprovado, preparar envio", pedido_id)

    def pedido_cancelado(self, pedido_id):
        logger.info("Pedido %s cancelado, estoque devolvido", pedido_id)
