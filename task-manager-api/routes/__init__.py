from routes.auth_routes import create_auth_blueprint
from routes.category_routes import create_category_blueprint
from routes.report_routes import create_report_blueprint
from routes.system_routes import create_system_blueprint
from routes.task_routes import create_task_blueprint
from routes.user_routes import create_user_blueprint


def register_routes(app, *, auth, controllers):
    app.register_blueprint(create_system_blueprint(controllers['system']))
    app.register_blueprint(create_auth_blueprint(controllers['auth']))
    app.register_blueprint(create_task_blueprint(controllers['task'], auth))
    app.register_blueprint(create_user_blueprint(controllers['user'], auth))
    app.register_blueprint(create_category_blueprint(controllers['category'], auth))
    app.register_blueprint(create_report_blueprint(controllers['report'], auth))
