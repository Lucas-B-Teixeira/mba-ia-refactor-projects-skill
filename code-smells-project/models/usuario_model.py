import hmac

from werkzeug.security import check_password_hash, generate_password_hash

from config.constants import TIPO_USUARIO_PADRAO

# Sem a senha: o hash nunca sai do model.
CAMPOS_PUBLICOS = ("id", "nome", "email", "tipo", "criado_em")


def _para_dict(row):
    return {campo: row[campo] for campo in CAMPOS_PUBLICOS}


def _eh_hash(armazenada):
    """Hashes do werkzeug têm o formato 'metodo$salt$hash'; senha antiga em texto não."""
    return armazenada is not None and armazenada.count("$") == 2


class UsuarioModel:
    def __init__(self, get_db):
        self._get_db = get_db

    def listar(self):
        rows = self._get_db().execute("SELECT * FROM usuarios").fetchall()
        return [_para_dict(row) for row in rows]

    def contar(self):
        return self._get_db().execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]

    def buscar_por_id(self, usuario_id):
        row = self._get_db().execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
        return _para_dict(row) if row else None

    def criar(self, nome, email, senha, tipo=TIPO_USUARIO_PADRAO):
        db = self._get_db()
        cursor = db.execute(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            (nome, email, generate_password_hash(senha), tipo),
        )
        db.commit()
        return cursor.lastrowid

    def autenticar(self, email, senha):
        """Devolve id, nome, email e tipo se as credenciais forem válidas; senão None."""
        db = self._get_db()
        row = db.execute("SELECT * FROM usuarios WHERE email = ?", (email,)).fetchone()
        if row is None:
            return None

        armazenada = row["senha"]
        if _eh_hash(armazenada):
            valida = check_password_hash(armazenada, senha)
        else:
            # Registro antigo em texto puro: aceita uma última vez e regrava com hash.
            valida = hmac.compare_digest((armazenada or "").encode(), senha.encode())
            if valida:
                db.execute(
                    "UPDATE usuarios SET senha = ? WHERE id = ?",
                    (generate_password_hash(senha), row["id"]),
                )
                db.commit()

        if not valida:
            return None
        return {"id": row["id"], "nome": row["nome"], "email": row["email"], "tipo": row["tipo"]}
