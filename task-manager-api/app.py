import logging

from flask import Flask
from flask_cors import CORS

from config.settings import Settings
from database import init_db
from middlewares.error_handler import register_error_handlers
from routes import register_routes
from services.notification_service import NotificationService


def create_app(settings=Settings):
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')

    app = Flask(__name__)
    app.config.from_object(settings)

    CORS(app)
    init_db(app)
    app.extensions['notification_service'] = NotificationService(
        settings.SMTP_HOST, settings.SMTP_PORT, settings.SMTP_USER, settings.SMTP_PASSWORD)

    register_routes(app)
    register_error_handlers(app)
    return app


if __name__ == '__main__':
    create_app().run(host=Settings.HOST, port=Settings.PORT, debug=Settings.DEBUG)
