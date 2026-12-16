import logging

from controllers.validators import numero_opcional, validar_produto
from errors import NotFoundError

logger = logging.getLogger(__name__)


class ProdutoController:
    def __init__(self, produto_model):
        self.produto_model = produto_model

    def listar(self):
        produtos = self.produto_model.listar()
        logger.info("Listando %d produtos", len(produtos))
        return {"dados": produtos, "sucesso": True}, 200

    def buscar_por_id(self, produto_id):
        produto = self.produto_model.buscar_por_id(produto_id)
        if not produto:
            raise NotFoundError("Produto não encontrado", include_success=True)
        return {"dados": produto, "sucesso": True}, 200

    def criar(self, dados):
        nome, descricao, preco, estoque, categoria = validar_produto(dados, completo=True)
        produto_id = self.produto_model.criar(nome, descricao, preco, estoque, categoria)
        logger.info("Produto criado com ID %s", produto_id)
        return {"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}, 201

    def atualizar(self, produto_id, dados):
        if not self.produto_model.buscar_por_id(produto_id):
            raise NotFoundError("Produto não encontrado")
        nome, descricao, preco, estoque, categoria = validar_produto(dados, completo=False)
        self.produto_model.atualizar(produto_id, nome, descricao, preco, estoque, categoria)
        return {"sucesso": True, "mensagem": "Produto atualizado"}, 200

    def deletar(self, produto_id):
        if not self.produto_model.buscar_por_id(produto_id):
            raise NotFoundError("Produto não encontrado")
        self.produto_model.deletar(produto_id)
        logger.info("Produto %s deletado", produto_id)
        return {"sucesso": True, "mensagem": "Produto deletado"}, 200

    def buscar(self, termo, categoria, preco_min, preco_max):
        preco_min = numero_opcional(preco_min, "preco_min inválido")
        preco_max = numero_opcional(preco_max, "preco_max inválido")
        resultados = self.produto_model.buscar(termo, categoria, preco_min, preco_max)
        return {"dados": resultados, "total": len(resultados), "sucesso": True}, 200
