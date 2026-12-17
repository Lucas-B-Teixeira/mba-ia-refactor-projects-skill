from flask import Blueprint, jsonify, request


def create_category_blueprint(category_controller, auth):
    category_bp = Blueprint('categories', __name__)

    @category_bp.route('/categories', methods=['GET'])
    @auth.require_auth
    def get_categories():
        return jsonify(category_controller.list_all()), 200

    @category_bp.route('/categories', methods=['POST'])
    @auth.require_admin
    def create_category():
        return jsonify(category_controller.create(request.get_json(silent=True))), 201

    @category_bp.route('/categories/<int:category_id>', methods=['PUT'])
    @auth.require_admin
    def update_category(category_id):
        data = request.get_json(silent=True)
        return jsonify(category_controller.update(category_id, data)), 200

    @category_bp.route('/categories/<int:category_id>', methods=['DELETE'])
    @auth.require_admin
    def delete_category(category_id):
        return jsonify(category_controller.delete(category_id)), 200

    return category_bp
