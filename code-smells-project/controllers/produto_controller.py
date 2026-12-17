import logging

from controllers import validators
from errors import NotFoundError

logger = logging.getLogger(__name__)


class ProdutoController:
    def __init__(self, produto_model, transaction):
        self._produtos = produto_model
        self._transaction = transaction

    def _obter(self, produto_id, com_sucesso=False):
        produto = self._produtos.buscar_por_id(produto_id)
        if not produto:
            raise NotFoundError("Produto não encontrado", include_success=com_sucesso)
        return produto

    def listar(self):
        produtos = self._produtos.listar()
        logger.info("Listando %d produtos", len(produtos))
        return {"dados": produtos, "sucesso": True}, 200

    def buscar_por_id(self, produto_id):
        return {"dados": self._obter(produto_id, com_sucesso=True), "sucesso": True}, 200

    def buscar(self, termo, categoria, preco_min, preco_max):
        preco_min = validators.validar_filtro_preco(preco_min, "Preço mínimo")
        preco_max = validators.validar_filtro_preco(preco_max, "Preço máximo")
        resultados = self._produtos.buscar(termo, categoria, preco_min, preco_max)
        return {"dados": resultados, "total": len(resultados), "sucesso": True}, 200

    def criar(self, dados):
        campos = validators.validar_produto(dados)
        with self._transaction():
            produto_id = self._produtos.criar(**campos)
        logger.info("Produto criado com ID %s", produto_id)
        return {"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}, 201

    def atualizar(self, produto_id, dados):
        self._obter(produto_id)
        campos = validators.validar_produto(dados)
        with self._transaction():
            self._produtos.atualizar(produto_id, **campos)
        return {"sucesso": True, "mensagem": "Produto atualizado"}, 200

    def deletar(self, produto_id):
        self._obter(produto_id)
        with self._transaction():
            self._produtos.deletar(produto_id)
        logger.info("Produto %s deletado", produto_id)
        return {"sucesso": True, "mensagem": "Produto deletado"}, 200
