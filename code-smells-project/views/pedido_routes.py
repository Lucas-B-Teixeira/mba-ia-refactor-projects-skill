from flask import Blueprint, g, request

from views import json_response


def create_blueprint(controller, auth):
    bp = Blueprint("pedidos", __name__)

    @bp.post("/pedidos")
    @auth.require_auth
    def criar():
        return json_response(controller.criar(request.get_json(silent=True), g.current_user))

    @bp.get("/pedidos")
    @auth.require_admin
    def listar_todos():
        return json_response(controller.listar_todos())

    @bp.get("/pedidos/usuario/<int:usuario_id>")
    @auth.require_self_or_admin("usuario_id")
    def listar_por_usuario(usuario_id):
        return json_response(controller.listar_por_usuario(usuario_id))

    @bp.put("/pedidos/<int:pedido_id>/status")
    @auth.require_admin
    def atualizar_status(pedido_id):
        return json_response(controller.atualizar_status(pedido_id, request.get_json(silent=True)))

    return bp
