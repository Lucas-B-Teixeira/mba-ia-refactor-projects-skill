import logging

from config.constants import STATUS_APROVADO, STATUS_CANCELADO, STATUS_PEDIDO, TIPO_ADMIN
from controllers import validators
from errors import ForbiddenError, NotFoundError, ValidationError

logger = logging.getLogger(__name__)


class PedidoController:
    def __init__(self, pedido_model, produto_model, usuario_model, notificacoes, transaction):
        self._pedidos = pedido_model
        self._produtos = produto_model
        self._usuarios = usuario_model
        self._notificacoes = notificacoes
        self._transaction = transaction

    def criar(self, dados, usuario_atual):
        validators.exigir_objeto(dados)
        usuario_id = dados.get("usuario_id")
        if not usuario_id:
            raise ValidationError("Usuario ID é obrigatório")
        itens = dados.get("itens", [])
        if not itens:
            raise ValidationError("Pedido deve ter pelo menos 1 item")
        if not validators.inteiro_positivo(usuario_id):
            raise ValidationError("Usuario ID inválido")
        validators.validar_itens_pedido(itens)
        if usuario_atual["tipo"] != TIPO_ADMIN and usuario_atual["id"] != usuario_id:
            raise ForbiddenError("Acesso negado")
        if not self._usuarios.buscar_por_id(usuario_id):
            raise NotFoundError("Usuário não encontrado")

        with self._transaction():
            resultado = self._gravar_pedido(usuario_id, itens)
        self._notificacoes.pedido_criado(resultado["pedido_id"], usuario_id)
        return {"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}, 201

    def _gravar_pedido(self, usuario_id, itens):
        produtos = self._produtos.buscar_por_ids(item["produto_id"] for item in itens)
        total = 0
        for item in itens:
            produto = produtos.get(item["produto_id"])
            if produto is None:
                raise ValidationError("Produto " + str(item["produto_id"]) + " não encontrado", include_success=True)
            if produto["estoque"] < item["quantidade"]:
                raise ValidationError("Estoque insuficiente para " + produto["nome"], include_success=True)
            total = total + produto["preco"] * item["quantidade"]

        pedido_id = self._pedidos.criar(usuario_id, total)
        for item in itens:
            produto = produtos[item["produto_id"]]
            if not self._produtos.baixar_estoque(produto["id"], item["quantidade"]):
                raise ValidationError("Estoque insuficiente para " + produto["nome"], include_success=True)
            self._pedidos.adicionar_item(pedido_id, produto["id"], item["quantidade"], produto["preco"])
        return {"pedido_id": pedido_id, "total": total}

    def listar_todos(self):
        return {"dados": self._pedidos.listar(), "sucesso": True}, 200

    def listar_por_usuario(self, usuario_id):
        return {"dados": self._pedidos.listar(usuario_id), "sucesso": True}, 200

    def atualizar_status(self, pedido_id, dados):
        validators.exigir_objeto(dados)
        novo_status = dados.get("status", "")
        if novo_status not in STATUS_PEDIDO:
            raise ValidationError("Status inválido")
        status_atual = self._pedidos.buscar_status(pedido_id)
        if status_atual is None:
            raise NotFoundError("Pedido não encontrado")

        with self._transaction():
            self._ajustar_estoque(pedido_id, status_atual, novo_status)
            self._pedidos.atualizar_status(pedido_id, novo_status)

        if novo_status == STATUS_APROVADO:
            self._notificacoes.pedido_aprovado(pedido_id)
        if novo_status == STATUS_CANCELADO:
            self._notificacoes.pedido_cancelado(pedido_id)
        return {"sucesso": True, "mensagem": "Status atualizado"}, 200

    def _ajustar_estoque(self, pedido_id, status_atual, novo_status):
        """Cancelar devolve o estoque reservado; reativar um cancelado reserva de novo."""
        if (status_atual == STATUS_CANCELADO) == (novo_status == STATUS_CANCELADO):
            return
        for produto_id, quantidade in self._pedidos.itens_com_produto(pedido_id):
            if novo_status == STATUS_CANCELADO:
                self._produtos.devolver_estoque(produto_id, quantidade)
            elif not self._produtos.baixar_estoque(produto_id, quantidade):
                raise ValidationError("Estoque insuficiente para reativar o pedido")
