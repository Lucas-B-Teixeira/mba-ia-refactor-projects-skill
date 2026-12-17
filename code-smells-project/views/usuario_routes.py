from flask import Blueprint, request

from views import json_response


def create_blueprint(controller, auth):
    bp = Blueprint("usuarios", __name__)

    @bp.get("/usuarios")
    @auth.require_admin
    def listar():
        return json_response(controller.listar())

    @bp.get("/usuarios/<int:usuario_id>")
    @auth.require_self_or_admin("usuario_id")
    def buscar_por_id(usuario_id):
        return json_response(controller.buscar_por_id(usuario_id))

    @bp.post("/usuarios")
    def criar():
        return json_response(controller.criar(request.get_json(silent=True)))

    @bp.post("/login")
    def login():
        return json_response(controller.login(request.get_json(silent=True)))

    return bp
