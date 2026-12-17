"""Acesso a dados de pedidos e itens. Não faz commit: a transação é do chamador."""
from config.constants import PRODUTO_DESCONHECIDO, STATUS_APROVADO, STATUS_CANCELADO, STATUS_PENDENTE

CONSULTA_PEDIDOS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.produto_id, i.quantidade, i.preco_unitario, pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
"""


def _agrupar(rows):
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
        if row["quantidade"] is not None:
            pedido["itens"].append({
                "produto_id": row["produto_id"],
                "produto_nome": row["produto_nome"] or PRODUTO_DESCONHECIDO,
                "quantidade": row["quantidade"],
                "preco_unitario": row["preco_unitario"],
            })
    return list(pedidos.values())


class PedidoModel:
    def __init__(self, get_db):
        self._get_db = get_db

    def listar(self, usuario_id=None):
        consulta, parametros = CONSULTA_PEDIDOS, []
        if usuario_id is not None:
            consulta += " WHERE p.usuario_id = ?"
            parametros.append(usuario_id)
        rows = self._get_db().execute(consulta + " ORDER BY p.id, i.id", parametros).fetchall()
        return _agrupar(rows)

    def buscar_status(self, pedido_id):
        row = self._get_db().execute("SELECT status FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
        return row["status"] if row else None

    def criar(self, usuario_id, total):
        cursor = self._get_db().execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
            (usuario_id, STATUS_PENDENTE, total),
        )
        return cursor.lastrowid

    def adicionar_item(self, pedido_id, produto_id, quantidade, preco_unitario):
        self._get_db().execute(
            "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
            (pedido_id, produto_id, quantidade, preco_unitario),
        )

    def itens_com_produto(self, pedido_id):
        rows = self._get_db().execute(
            "SELECT produto_id, quantidade FROM itens_pedido WHERE pedido_id = ? AND produto_id IS NOT NULL",
            (pedido_id,),
        ).fetchall()
        return [(row["produto_id"], row["quantidade"]) for row in rows]

    def atualizar_status(self, pedido_id, novo_status):
        self._get_db().execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))

    def estatisticas(self):
        row = self._get_db().execute(
            """
            SELECT COUNT(*) AS total_pedidos,
                   COALESCE(SUM(total), 0) AS faturamento,
                   COALESCE(SUM(status = ?), 0) AS pendentes,
                   COALESCE(SUM(status = ?), 0) AS aprovados,
                   COALESCE(SUM(status = ?), 0) AS cancelados
            FROM pedidos
            """,
            (STATUS_PENDENTE, STATUS_APROVADO, STATUS_CANCELADO),
        ).fetchone()
        return dict(row)

    def contar(self):
        return self._get_db().execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]

    def apagar_todos(self):
        db = self._get_db()
        db.execute("DELETE FROM itens_pedido")
        db.execute("DELETE FROM pedidos")
