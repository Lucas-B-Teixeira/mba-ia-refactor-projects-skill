from config.constants import STATUS_PEDIDO_INICIAL
from errors import ValidationError

_SELECT_PEDIDOS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.produto_id, i.quantidade, i.preco_unitario, pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
"""


def _agrupar_pedidos(rows):
    """Agrupa as linhas do JOIN em pedidos com a lista de itens, na ordem original."""
    pedidos = {}
    for row in rows:
        pedido = pedidos.setdefault(row["id"], {
            "id": row["id"],
            "usuario_id": row["usuario_id"],
            "status": row["status"],
            "total": row["total"],
            "criado_em": row["criado_em"],
            "itens": [],
        })
        if row["produto_id"] is not None:
            pedido["itens"].append({
                "produto_id": row["produto_id"],
                "produto_nome": row["produto_nome"] or "Desconhecido",
                "quantidade": row["quantidade"],
                "preco_unitario": row["preco_unitario"],
            })
    return list(pedidos.values())


class PedidoModel:
    def __init__(self, get_db):
        self._get_db = get_db

    def criar(self, usuario_id, itens, produtos, total):
        """Grava pedido, itens e baixa de estoque numa única transação.

        `itens` já vem validado e `produtos` é {id: produto}. A baixa só acontece se
        ainda houver estoque (UPDATE condicional), o que evita corrida entre checar e atualizar.
        """
        db = self._get_db()
        with db:  # commit se tudo der certo, rollback em qualquer exceção
            cursor = db.execute(
                "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
                (usuario_id, STATUS_PEDIDO_INICIAL, total),
            )
            pedido_id = cursor.lastrowid
            for item in itens:
                produto = produtos[item["produto_id"]]
                db.execute(
                    "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) "
                    "VALUES (?, ?, ?, ?)",
                    (pedido_id, item["produto_id"], item["quantidade"], produto["preco"]),
                )
                baixa = db.execute(
                    "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                    (item["quantidade"], item["produto_id"], item["quantidade"]),
                )
                if baixa.rowcount == 0:
                    raise ValidationError("Estoque insuficiente para " + produto["nome"], include_success=True)
        return pedido_id

    def listar_todos(self):
        rows = self._get_db().execute(_SELECT_PEDIDOS + " ORDER BY p.id, i.id").fetchall()
        return _agrupar_pedidos(rows)

    def listar_por_usuario(self, usuario_id):
        rows = self._get_db().execute(
            _SELECT_PEDIDOS + " WHERE p.usuario_id = ? ORDER BY p.id, i.id", (usuario_id,)
        ).fetchall()
        return _agrupar_pedidos(rows)

    def existe(self, pedido_id):
        row = self._get_db().execute("SELECT 1 FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
        return row is not None

    def atualizar_status(self, pedido_id, novo_status):
        db = self._get_db()
        db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))
        db.commit()

    def resumo_vendas(self):
        """Totais para o relatório: quantidade, faturamento e contagem por status."""
        db = self._get_db()
        total_pedidos, faturamento = db.execute("SELECT COUNT(*), SUM(total) FROM pedidos").fetchone()
        por_status = {
            row["status"]: row["quantidade"]
            for row in db.execute("SELECT status, COUNT(*) AS quantidade FROM pedidos GROUP BY status")
        }
        return {
            "total_pedidos": total_pedidos,
            "faturamento": faturamento if faturamento is not None else 0,
            "por_status": por_status,
        }

    def contar(self):
        return self._get_db().execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]
