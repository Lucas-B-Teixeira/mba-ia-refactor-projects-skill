from flask import jsonify
from werkzeug.exceptions import HTTPException

from errors import AppError

UNEXPECTED_ERROR_MESSAGE = 'Erro interno'


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(error):
        return jsonify(error.to_body()), error.status_code

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        if isinstance(error, HTTPException):
            return error
        app.logger.exception('Erro não tratado')
        return jsonify({'error': UNEXPECTED_ERROR_MESSAGE}), 500
