from config.constants import STATUS_PEDIDO
from controllers.validators import exigir_corpo, inteiro
from errors import NotFoundError, ValidationError


class PedidoController:
    def __init__(self, pedido_model, produto_model, notification_service):
        self.pedido_model = pedido_model
        self.produto_model = produto_model
        self.notification_service = notification_service

    def criar(self, dados):
        exigir_corpo(dados)
        usuario_id = dados.get("usuario_id")
        itens = dados.get("itens", [])
        if not usuario_id:
            raise ValidationError("Usuario ID é obrigatório")
        if not itens or not isinstance(itens, list):
            raise ValidationError("Pedido deve ter pelo menos 1 item")

        usuario_id = inteiro(usuario_id, "Usuario ID inválido")
        itens = [self._normalizar_item(item) for item in itens]
        produtos = self.produto_model.buscar_por_ids(item["produto_id"] for item in itens)

        total = 0
        for item in itens:
            produto = produtos.get(item["produto_id"])
            if produto is None:
                raise ValidationError("Produto " + str(item["produto_id"]) + " não encontrado", include_success=True)
            if produto["estoque"] < item["quantidade"]:
                raise ValidationError("Estoque insuficiente para " + produto["nome"], include_success=True)
            total = total + (produto["preco"] * item["quantidade"])

        pedido_id = self.pedido_model.criar(usuario_id, itens, produtos, total)
        self.notification_service.pedido_criado(pedido_id, usuario_id)
        resultado = {"pedido_id": pedido_id, "total": total}
        return {"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}, 201

    @staticmethod
    def _normalizar_item(item):
        if not isinstance(item, dict) or "produto_id" not in item or "quantidade" not in item:
            raise ValidationError("Cada item deve ter produto_id e quantidade")
        quantidade = inteiro(item["quantidade"], "Quantidade inválida")
        if quantidade <= 0:
            raise ValidationError("Quantidade deve ser maior que zero")
        return {
            "produto_id": inteiro(item["produto_id"], "Produto ID inválido"),
            "quantidade": quantidade,
        }

    def listar_todos(self):
        return {"dados": self.pedido_model.listar_todos(), "sucesso": True}, 200

    def listar_por_usuario(self, usuario_id):
        return {"dados": self.pedido_model.listar_por_usuario(usuario_id), "sucesso": True}, 200

    def atualizar_status(self, pedido_id, dados):
        novo_status = dados.get("status", "") if isinstance(dados, dict) else ""
        if novo_status not in STATUS_PEDIDO:
            raise ValidationError("Status inválido")
        if not self.pedido_model.existe(pedido_id):
            raise NotFoundError("Pedido não encontrado")

        self.pedido_model.atualizar_status(pedido_id, novo_status)
        self.notification_service.status_pedido_alterado(pedido_id, novo_status)
        return {"sucesso": True, "mensagem": "Status atualizado"}, 200
