from flask import Blueprint, g, jsonify, request


def create_user_blueprint(user_controller, auth):
    user_bp = Blueprint('users', __name__)

    @user_bp.route('/users', methods=['GET'])
    @auth.require_auth
    def list_users():
        return jsonify(user_controller.list_all(g.current_user)), 200

    @user_bp.route('/users/<int:user_id>', methods=['GET'])
    @auth.require_auth
    def get_user(user_id):
        return jsonify(user_controller.get(user_id, g.current_user)), 200

    @user_bp.route('/users', methods=['POST'])
    @auth.optional_auth
    def create_user():
        return jsonify(user_controller.create(request.get_json(silent=True), g.current_user)), 201

    @user_bp.route('/users/<int:user_id>', methods=['PUT'])
    @auth.require_auth
    def update_user(user_id):
        data = request.get_json(silent=True)
        return jsonify(user_controller.update(user_id, data, g.current_user)), 200

    @user_bp.route('/users/<int:user_id>', methods=['DELETE'])
    @auth.require_admin
    def delete_user(user_id):
        return jsonify(user_controller.delete(user_id)), 200

    @user_bp.route('/users/<int:user_id>/tasks', methods=['GET'])
    @auth.require_auth
    def get_user_tasks(user_id):
        return jsonify(user_controller.list_tasks(user_id, g.current_user)), 200

    return user_bp
