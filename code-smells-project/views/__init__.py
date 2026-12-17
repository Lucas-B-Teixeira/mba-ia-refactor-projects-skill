from flask import jsonify


def json_response(resultado):
    """Converte o par (corpo, status) devolvido pelos controllers em resposta HTTP."""
    corpo, status = resultado
    return jsonify(corpo), status
