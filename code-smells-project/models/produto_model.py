"""Acesso a dados de produtos. Não faz commit: a transação é do chamador."""
CAMPOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")


def to_dict(row):
    return {campo: row[campo] for campo in CAMPOS}


class ProdutoModel:
    def __init__(self, get_db):
        self._get_db = get_db

    def listar(self):
        rows = self._get_db().execute("SELECT * FROM produtos").fetchall()
        return [to_dict(row) for row in rows]

    def buscar_por_id(self, produto_id):
        row = self._get_db().execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
        return to_dict(row) if row else None

    def buscar_por_ids(self, ids):
        """Devolve {id: produto} em uma única query."""
        ids = list(set(ids))
        if not ids:
            return {}
        marcadores = ", ".join("?" for _ in ids)
        rows = self._get_db().execute(
            "SELECT * FROM produtos WHERE id IN (" + marcadores + ")", ids
        ).fetchall()
        return {row["id"]: to_dict(row) for row in rows}

    def buscar(self, termo, categoria=None, preco_min=None, preco_max=None):
        clausulas, parametros = ["1=1"], []
        if termo:
            clausulas.append("(nome LIKE ? OR descricao LIKE ?)")
            parametros += ["%" + termo + "%", "%" + termo + "%"]
        if categoria:
            clausulas.append("categoria = ?")
            parametros.append(categoria)
        if preco_min:
            clausulas.append("preco >= ?")
            parametros.append(preco_min)
        if preco_max:
            clausulas.append("preco <= ?")
            parametros.append(preco_max)
        rows = self._get_db().execute(
            "SELECT * FROM produtos WHERE " + " AND ".join(clausulas), parametros
        ).fetchall()
        return [to_dict(row) for row in rows]

    def criar(self, nome, descricao, preco, estoque, categoria):
        cursor = self._get_db().execute(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            (nome, descricao, preco, estoque, categoria),
        )
        return cursor.lastrowid

    def atualizar(self, produto_id, nome, descricao, preco, estoque, categoria):
        self._get_db().execute(
            "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
            (nome, descricao, preco, estoque, categoria, produto_id),
        )

    def deletar(self, produto_id):
        self._get_db().execute("DELETE FROM produtos WHERE id = ?", (produto_id,))

    def baixar_estoque(self, produto_id, quantidade):
        """Baixa o estoque só se houver saldo. Devolve False quando não havia."""
        cursor = self._get_db().execute(
            "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
            (quantidade, produto_id, quantidade),
        )
        return cursor.rowcount == 1

    def devolver_estoque(self, produto_id, quantidade):
        self._get_db().execute(
            "UPDATE produtos SET estoque = estoque + ? WHERE id = ?", (quantidade, produto_id)
        )

    def contar(self):
        return self._get_db().execute("SELECT COUNT(*) FROM produtos").fetchone()[0]

    def apagar_todos(self):
        self._get_db().execute("DELETE FROM produtos")
