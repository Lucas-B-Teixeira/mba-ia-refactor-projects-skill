import logging

from controllers.validators import exigir_corpo
from errors import AuthenticationError, NotFoundError, ValidationError

logger = logging.getLogger(__name__)


class UsuarioController:
    def __init__(self, usuario_model):
        self.usuario_model = usuario_model

    def listar(self):
        return {"dados": self.usuario_model.listar(), "sucesso": True}, 200

    def buscar_por_id(self, usuario_id):
        usuario = self.usuario_model.buscar_por_id(usuario_id)
        if not usuario:
            raise NotFoundError("Usuário não encontrado")
        return {"dados": usuario, "sucesso": True}, 200

    def criar(self, dados):
        exigir_corpo(dados)
        nome = dados.get("nome", "")
        email = dados.get("email", "")
        senha = dados.get("senha", "")
        if not nome or not email or not senha:
            raise ValidationError("Nome, email e senha são obrigatórios")
        if not all(isinstance(v, str) for v in (nome, email, senha)):
            raise ValidationError("Nome, email e senha devem ser texto")

        usuario_id = self.usuario_model.criar(nome, email, senha)
        logger.info("Usuário criado com ID %s", usuario_id)
        return {"dados": {"id": usuario_id}, "sucesso": True}, 201

    def login(self, dados):
        exigir_corpo(dados)
        email = dados.get("email", "")
        senha = dados.get("senha", "")
        if not email or not senha:
            raise ValidationError("Email e senha são obrigatórios")
        if not isinstance(email, str) or not isinstance(senha, str):
            raise ValidationError("Email e senha devem ser texto")

        usuario = self.usuario_model.autenticar(email, senha)
        if not usuario:
            logger.info("Login falhou")
            raise AuthenticationError("Email ou senha inválidos", include_success=True)
        logger.info("Login bem-sucedido para o usuário %s", usuario["id"])
        return {"dados": usuario, "sucesso": True, "mensagem": "Login OK"}, 200
