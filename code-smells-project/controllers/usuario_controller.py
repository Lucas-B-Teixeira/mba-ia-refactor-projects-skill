import logging

from controllers import validators
from errors import NotFoundError, ValidationError, UnauthorizedError

logger = logging.getLogger(__name__)

CAMPOS_LOGIN = ("id", "nome", "email", "tipo")


class UsuarioController:
    def __init__(self, usuario_model, token_service, transaction):
        self._usuarios = usuario_model
        self._tokens = token_service
        self._transaction = transaction

    def listar(self):
        return {"dados": self._usuarios.listar(), "sucesso": True}, 200

    def buscar_por_id(self, usuario_id):
        usuario = self._usuarios.buscar_por_id(usuario_id)
        if not usuario:
            raise NotFoundError("Usuário não encontrado")
        return {"dados": usuario, "sucesso": True}, 200

    def criar(self, dados):
        validators.exigir_objeto(dados)
        nome, email, senha = dados.get("nome", ""), dados.get("email", ""), dados.get("senha", "")
        if not nome or not email or not senha:
            raise ValidationError("Nome, email e senha são obrigatórios")
        if not all(isinstance(valor, str) for valor in (nome, email, senha)):
            raise ValidationError("Nome, email e senha devem ser texto")
        with self._transaction():
            usuario_id = self._usuarios.criar(nome, email, senha)
        logger.info("Usuário criado com ID %s", usuario_id)
        return {"dados": {"id": usuario_id}, "sucesso": True}, 201

    def login(self, dados):
        validators.exigir_objeto(dados)
        email, senha = dados.get("email", ""), dados.get("senha", "")
        if not email or not senha:
            raise ValidationError("Email e senha são obrigatórios")
        if not isinstance(email, str) or not isinstance(senha, str):
            raise ValidationError("Email e senha devem ser texto")
        usuario = self._usuarios.autenticar(email, senha)
        if not usuario:
            logger.warning("Login falhou para o usuário informado")
            raise UnauthorizedError("Email ou senha inválidos", include_success=True)
        logger.info("Login bem-sucedido do usuário %s", usuario["id"])
        resposta = {campo: usuario[campo] for campo in CAMPOS_LOGIN}
        resposta["token"] = self._tokens.gerar(usuario["id"], usuario["tipo"])
        return {"dados": resposta, "sucesso": True, "mensagem": "Login OK"}, 200
