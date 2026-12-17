"""Entry point: monta a aplicação (composition root) e sobe o servidor."""
import logging

from flask import Flask
from flask_cors import CORS

from config.settings import Settings
from controllers.auth_controller import AuthController
from controllers.category_controller import CategoryController
from controllers.report_controller import ReportController
from controllers.system_controller import SystemController
from controllers.task_controller import TaskController
from controllers.user_controller import UserController
from database import db
from middlewares.auth import AuthMiddleware
from middlewares.error_handler import register_error_handlers
from routes import register_routes
from services.notification_service import NotificationService
from services.token_service import TokenService


def create_app(settings=None):
    settings = settings or Settings.from_env()
    logging.basicConfig(
        level=settings.log_level,
        format='%(asctime)s %(levelname)s %(name)s: %(message)s',
    )

    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = settings.database_url
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = settings.secret_key

    CORS(app)
    db.init_app(app)

    token_service = TokenService(settings.secret_key, settings.token_ttl_seconds)
    notification_service = NotificationService(
        settings.smtp_host, settings.smtp_port, settings.smtp_user, settings.smtp_password
    )
    controllers = {
        'system': SystemController(),
        'auth': AuthController(token_service),
        'task': TaskController(notification_service),
        'user': UserController(),
        'category': CategoryController(),
        'report': ReportController(),
    }

    register_routes(app, auth=AuthMiddleware(token_service), controllers=controllers)
    register_error_handlers(app)

    with app.app_context():
        db.create_all()

    return app


def main():
    settings = Settings.from_env()
    app = create_app(settings)
    app.run(host=settings.host, port=settings.port, debug=settings.debug)


if __name__ == '__main__':
    main()
