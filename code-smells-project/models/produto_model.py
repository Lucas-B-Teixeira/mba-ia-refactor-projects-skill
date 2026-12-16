CAMPOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")


def _para_dict(row):
    return {campo: row[campo] for campo in CAMPOS}


class ProdutoModel:
    def __init__(self, get_db):
        self._get_db = get_db

    def listar(self):
        rows = self._get_db().execute("SELECT * FROM produtos").fetchall()
        return [_para_dict(row) for row in rows]

    def contar(self):
        return self._get_db().execute("SELECT COUNT(*) FROM produtos").fetchone()[0]

    def buscar_por_id(self, produto_id):
        row = self._get_db().execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
        return _para_dict(row) if row else None

    def buscar_por_ids(self, ids):
        """Devolve {id: produto} para os ids informados, em uma única query."""
        ids = list(set(ids))
        if not ids:
            return {}
        placeholders = ",".join("?" for _ in ids)
        rows = self._get_db().execute(
            "SELECT * FROM produtos WHERE id IN (" + placeholders + ")", ids
        ).fetchall()
        return {row["id"]: _para_dict(row) for row in rows}

    def criar(self, nome, descricao, preco, estoque, categoria):
        db = self._get_db()
        cursor = db.execute(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            (nome, descricao, preco, estoque, categoria),
        )
        db.commit()
        return cursor.lastrowid

    def atualizar(self, produto_id, nome, descricao, preco, estoque, categoria):
        db = self._get_db()
        db.execute(
            "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
            (nome, descricao, preco, estoque, categoria, produto_id),
        )
        db.commit()

    def deletar(self, produto_id):
        db = self._get_db()
        db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
        db.commit()

    def buscar(self, termo, categoria=None, preco_min=None, preco_max=None):
        clausulas, params = ["1=1"], []
        if termo:
            clausulas.append("(nome LIKE ? OR descricao LIKE ?)")
            params += [f"%{termo}%", f"%{termo}%"]
        if categoria:
            clausulas.append("categoria = ?")
            params.append(categoria)
        if preco_min:
            clausulas.append("preco >= ?")
            params.append(preco_min)
        if preco_max:
            clausulas.append("preco <= ?")
            params.append(preco_max)
        rows = self._get_db().execute(
            "SELECT * FROM produtos WHERE " + " AND ".join(clausulas), params
        ).fetchall()
        return [_para_dict(row) for row in rows]
