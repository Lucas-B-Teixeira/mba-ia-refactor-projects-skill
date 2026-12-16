from flask import Blueprint, jsonify

from middlewares.admin_guard import require_admin


def build_sistema_routes(sistema_controller, relatorio_controller):
    bp = Blueprint("sistema", __name__)

    @bp.get("/")
    def index():
        corpo, status = sistema_controller.index()
        return jsonify(corpo), status

    @bp.get("/health")
    def health_check():
        corpo, status = sistema_controller.health()
        return jsonify(corpo), status

    @bp.get("/relatorios/vendas")
    @require_admin
    def relatorio_vendas():
        corpo, status = relatorio_controller.vendas()
        return jsonify(corpo), status

    @bp.post("/admin/reset-db")
    @require_admin
    def reset_database():
        corpo, status = sistema_controller.resetar_banco()
        return jsonify(corpo), status

    @bp.post("/admin/query")
    @require_admin
    def executar_query():
        corpo, status = sistema_controller.executar_query()
        return jsonify(corpo), status

    return bp
