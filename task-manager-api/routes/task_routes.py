from flask import Blueprint, g, jsonify, request


def create_task_blueprint(task_controller, auth):
    task_bp = Blueprint('tasks', __name__)

    @task_bp.route('/tasks', methods=['GET'])
    @auth.require_auth
    def list_tasks():
        return jsonify(task_controller.list_all()), 200

    @task_bp.route('/tasks/<int:task_id>', methods=['GET'])
    @auth.require_auth
    def get_task(task_id):
        return jsonify(task_controller.get(task_id)), 200

    @task_bp.route('/tasks', methods=['POST'])
    @auth.require_auth
    def create_task():
        return jsonify(task_controller.create(request.get_json(silent=True))), 201

    @task_bp.route('/tasks/<int:task_id>', methods=['PUT'])
    @auth.require_auth
    def update_task(task_id):
        return jsonify(task_controller.update(task_id, request.get_json(silent=True))), 200

    @task_bp.route('/tasks/<int:task_id>', methods=['DELETE'])
    @auth.require_auth
    def delete_task(task_id):
        return jsonify(task_controller.delete(task_id, g.current_user)), 200

    @task_bp.route('/tasks/search', methods=['GET'])
    @auth.require_auth
    def search_tasks():
        return jsonify(task_controller.search(request.args)), 200

    @task_bp.route('/tasks/stats', methods=['GET'])
    @auth.require_auth
    def task_stats():
        return jsonify(task_controller.stats()), 200

    return task_bp
