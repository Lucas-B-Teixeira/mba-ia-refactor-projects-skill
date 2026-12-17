from flask import Blueprint, request

from views import json_response


def create_blueprint(controller, auth):
    bp = Blueprint("produtos", __name__)

    @bp.get("/produtos")
    def listar():
        return json_response(controller.listar())

    @bp.get("/produtos/busca")
    def buscar():
        return json_response(controller.buscar(
            request.args.get("q", ""), request.args.get("categoria"),
            request.args.get("preco_min"), request.args.get("preco_max")))

    @bp.get("/produtos/<int:produto_id>")
    def buscar_por_id(produto_id):
        return json_response(controller.buscar_por_id(produto_id))

    @bp.post("/produtos")
    @auth.require_admin
    def criar():
        return json_response(controller.criar(request.get_json(silent=True)))

    @bp.put("/produtos/<int:produto_id>")
    @auth.require_admin
    def atualizar(produto_id):
        return json_response(controller.atualizar(produto_id, request.get_json(silent=True)))

    @bp.delete("/produtos/<int:produto_id>")
    @auth.require_admin
    def deletar(produto_id):
        return json_response(controller.deletar(produto_id))

    return bp
