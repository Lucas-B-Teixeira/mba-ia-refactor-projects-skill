from flask import Blueprint, g, jsonify


def create_report_blueprint(report_controller, auth):
    report_bp = Blueprint('reports', __name__)

    @report_bp.route('/reports/summary', methods=['GET'])
    @auth.require_auth
    def summary_report():
        return jsonify(report_controller.summary(g.current_user)), 200

    @report_bp.route('/reports/user/<int:user_id>', methods=['GET'])
    @auth.require_auth
    def user_report(user_id):
        return jsonify(report_controller.user_report(user_id, g.current_user)), 200

    return report_bp
