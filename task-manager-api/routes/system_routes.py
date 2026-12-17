from flask import Blueprint, jsonify


def create_system_blueprint(system_controller):
    system_bp = Blueprint('system', __name__)

    @system_bp.route('/health')
    def health():
        return jsonify(system_controller.health())

    @system_bp.route('/')
    def index():
        return jsonify(system_controller.index())

    return system_bp
