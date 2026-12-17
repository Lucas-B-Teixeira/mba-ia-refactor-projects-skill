"""Acesso a dados de usuários e regras de senha. Nunca devolve a senha."""
import hmac

from werkzeug.security import check_password_hash, generate_password_hash

from config.constants import TIPO_CLIENTE

CAMPOS = ("id", "nome", "email", "tipo", "criado_em")
PREFIXOS_HASH = ("scrypt:", "pbkdf2:")


def to_dict(row):
    return {campo: row[campo] for campo in CAMPOS}


def _is_hash(armazenada):
    return bool(armazenada) and armazenada.startswith(PREFIXOS_HASH)


def _confere_formato_legado(armazenada, senha):
    """Transição: senhas antigas gravadas em texto puro são aceitas só aqui,
    e o login regrava o hash novo logo em seguida."""
    return hmac.compare_digest((armazenada or "").encode(), senha.encode())


class UsuarioModel:
    def __init__(self, get_db):
        self._get_db = get_db

    def listar(self):
        rows = self._get_db().execute("SELECT * FROM usuarios").fetchall()
        return [to_dict(row) for row in rows]

    def buscar_por_id(self, usuario_id):
        row = self._get_db().execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
        return to_dict(row) if row else None

    def criar(self, nome, email, senha, tipo=TIPO_CLIENTE):
        return self.criar_com_hash(nome, email, generate_password_hash(senha), tipo)

    def criar_com_hash(self, nome, email, senha_hash, tipo=TIPO_CLIENTE):
        cursor = self._get_db().execute(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            (nome, email, senha_hash, tipo),
        )
        return cursor.lastrowid

    def autenticar(self, email, senha):
        """Devolve o usuário (sem senha) se e-mail e senha conferem, senão None."""
        db = self._get_db()
        rows = db.execute("SELECT * FROM usuarios WHERE email = ?", (email,)).fetchall()
        for row in rows:
            armazenada = row["senha"]
            if _is_hash(armazenada):
                if check_password_hash(armazenada, senha):
                    return to_dict(row)
            elif _confere_formato_legado(armazenada, senha):
                db.execute(
                    "UPDATE usuarios SET senha = ? WHERE id = ?",
                    (generate_password_hash(senha), row["id"]),
                )
                db.commit()
                return to_dict(row)
        return None

    def contar(self):
        return self._get_db().execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]

    def apagar_todos(self):
        self._get_db().execute("DELETE FROM usuarios")
