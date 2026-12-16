from routes.pedido_routes import build_pedido_routes
from routes.produto_routes import build_produto_routes
from routes.sistema_routes import build_sistema_routes
from routes.usuario_routes import build_usuario_routes


def register_routes(app, controllers):
    app.register_blueprint(build_produto_routes(controllers["produto"]))
    app.register_blueprint(build_usuario_routes(controllers["usuario"]))
    app.register_blueprint(build_pedido_routes(controllers["pedido"]))
    app.register_blueprint(build_sistema_routes(controllers["sistema"], controllers["relatorio"]))
