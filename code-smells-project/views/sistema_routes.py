from flask import Blueprint

from views import json_response


def create_blueprint(controller, auth):
    bp = Blueprint("sistema", __name__)

    @bp.get("/")
    def index():
        return json_response(controller.index())

    @bp.get("/health")
    def health():
        return json_response(controller.health())

    @bp.post("/admin/reset-db")
    @auth.require_admin
    def resetar_banco():
        return json_response(controller.resetar_banco())

    @bp.post("/admin/query")
    @auth.require_admin
    def executar_query():
        return json_response(controller.executar_query())

    return bp
