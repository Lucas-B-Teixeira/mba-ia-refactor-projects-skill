from flask import Blueprint

from views import json_response


def create_blueprint(controller, auth):
    bp = Blueprint("relatorios", __name__)

    @bp.get("/relatorios/vendas")
    @auth.require_admin
    def vendas():
        return json_response(controller.vendas())

    return bp
