import logging

from flask import Flask
from flask_cors import CORS

import database
from config.settings import Settings
from controllers.pedido_controller import PedidoController
from controllers.produto_controller import ProdutoController
from controllers.relatorio_controller import RelatorioController
from controllers.sistema_controller import SistemaController
from controllers.usuario_controller import UsuarioController
from middlewares.error_handler import register_error_handlers
from models.pedido_model import PedidoModel
from models.produto_model import ProdutoModel
from models.usuario_model import UsuarioModel
from routes import register_routes
from services.notification_service import NotificationService


def create_app(settings=Settings):
    """Composition root: monta configuração, dependências, rotas e tratamento de erro."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.config.from_object(settings)
    CORS(app)

    database.init_app(app)

    produto_model = ProdutoModel(database.get_db)
    usuario_model = UsuarioModel(database.get_db)
    pedido_model = PedidoModel(database.get_db)
    notification_service = NotificationService()

    controllers = {
        "produto": ProdutoController(produto_model),
        "usuario": UsuarioController(usuario_model),
        "pedido": PedidoController(pedido_model, produto_model, notification_service),
        "relatorio": RelatorioController(pedido_model),
        "sistema": SistemaController(produto_model, usuario_model, pedido_model, database.reset_db),
    }

    register_routes(app, controllers)
    register_error_handlers(app)
    return app


app = create_app()

if __name__ == "__main__":
    app.run(host=Settings.HOST, port=Settings.PORT, debug=Settings.DEBUG)
