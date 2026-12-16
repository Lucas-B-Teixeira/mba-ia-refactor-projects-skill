from flask import Blueprint, jsonify

from controllers import health_controller

health_bp = Blueprint('health', __name__)


@health_bp.route('/health')
def health():
    return jsonify(health_controller.health())


@health_bp.route('/')
def index():
    return jsonify(health_controller.index())
