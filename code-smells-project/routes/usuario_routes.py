from flask import Blueprint, jsonify, request


def build_usuario_routes(controller):
    bp = Blueprint("usuarios", __name__)

    @bp.get("/usuarios")
    def listar_usuarios():
        corpo, status = controller.listar()
        return jsonify(corpo), status

    @bp.get("/usuarios/<int:id>")
    def buscar_usuario(id):
        corpo, status = controller.buscar_por_id(id)
        return jsonify(corpo), status

    @bp.post("/usuarios")
    def criar_usuario():
        corpo, status = controller.criar(request.get_json(silent=True))
        return jsonify(corpo), status

    @bp.post("/login")
    def login():
        corpo, status = controller.login(request.get_json(silent=True))
        return jsonify(corpo), status

    return bp
