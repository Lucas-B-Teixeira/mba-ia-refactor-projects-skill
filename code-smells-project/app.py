"""Composition root: monta a aplicação e sobe o servidor."""
import logging

from flask import Flask
from flask_cors import CORS

import database
import seed
from config.settings import Settings
from controllers.pedido_controller import PedidoController
from controllers.produto_controller import ProdutoController
from controllers.relatorio_controller import RelatorioController
from controllers.sistema_controller import SistemaController
from controllers.usuario_controller import UsuarioController
from middlewares.auth import AuthMiddleware
from middlewares.error_handler import register_error_handlers
from models.pedido_model import PedidoModel
from models.produto_model import ProdutoModel
from models.usuario_model import UsuarioModel
from services.notification_service import NotificationService
from services.token_service import TokenService
from views import pedido_routes, produto_routes, relatorio_routes, sistema_routes, usuario_routes


def create_app(settings=Settings):
    logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    app = Flask(__name__)
    app.config.from_object(settings)
    CORS(app)
    database.init_app(app)

    produtos = ProdutoModel(database.get_db)
    usuarios = UsuarioModel(database.get_db)
    pedidos = PedidoModel(database.get_db)
    tokens = TokenService(settings.SECRET_KEY, settings.TOKEN_TTL_SECONDS)
    auth = AuthMiddleware(tokens)
    transaction = database.transaction

    produto_controller = ProdutoController(produtos, transaction)
    usuario_controller = UsuarioController(usuarios, tokens, transaction)
    pedido_controller = PedidoController(pedidos, produtos, usuarios, NotificationService(), transaction)
    relatorio_controller = RelatorioController(pedidos)
    sistema_controller = SistemaController(produtos, usuarios, pedidos, transaction, settings.ADMIN_ENABLED)

    app.register_blueprint(produto_routes.create_blueprint(produto_controller, auth))
    app.register_blueprint(usuario_routes.create_blueprint(usuario_controller, auth))
    app.register_blueprint(pedido_routes.create_blueprint(pedido_controller, auth))
    app.register_blueprint(relatorio_routes.create_blueprint(relatorio_controller, auth))
    app.register_blueprint(sistema_routes.create_blueprint(sistema_controller, auth))
    register_error_handlers(app)

    with app.app_context():
        database.init_schema()
        seed.seed_if_empty(produtos, usuarios, transaction)
    return app


if __name__ == "__main__":
    application = create_app()
    logging.getLogger(__name__).info("Servidor em http://%s:%s", Settings.HOST, Settings.PORT)
    application.run(host=Settings.HOST, port=Settings.PORT, debug=Settings.DEBUG)
