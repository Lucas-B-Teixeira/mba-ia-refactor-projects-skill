from flask import Blueprint, jsonify, request


def build_produto_routes(controller):
    bp = Blueprint("produtos", __name__)

    @bp.get("/produtos")
    def listar_produtos():
        corpo, status = controller.listar()
        return jsonify(corpo), status

    @bp.get("/produtos/busca")
    def buscar_produtos():
        corpo, status = controller.buscar(
            request.args.get("q", ""),
            request.args.get("categoria"),
            request.args.get("preco_min"),
            request.args.get("preco_max"),
        )
        return jsonify(corpo), status

    @bp.get("/produtos/<int:id>")
    def buscar_produto(id):
        corpo, status = controller.buscar_por_id(id)
        return jsonify(corpo), status

    @bp.post("/produtos")
    def criar_produto():
        corpo, status = controller.criar(request.get_json(silent=True))
        return jsonify(corpo), status

    @bp.put("/produtos/<int:id>")
    def atualizar_produto(id):
        corpo, status = controller.atualizar(id, request.get_json(silent=True))
        return jsonify(corpo), status

    @bp.delete("/produtos/<int:id>")
    def deletar_produto(id):
        corpo, status = controller.deletar(id)
        return jsonify(corpo), status

    return bp
