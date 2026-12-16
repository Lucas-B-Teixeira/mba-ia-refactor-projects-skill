from flask import jsonify
from werkzeug.exceptions import HTTPException

from errors import AppError


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def tratar_erro_de_dominio(err):
        return jsonify(err.to_body()), err.status_code

    @app.errorhandler(Exception)
    def tratar_erro_inesperado(err):
        if isinstance(err, HTTPException):  # 404/405 do próprio Flask seguem como estavam
            return err
        app.logger.exception("Erro não tratado")
        return jsonify({"erro": "Erro interno do servidor"}), 500
