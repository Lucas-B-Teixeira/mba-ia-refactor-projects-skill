import logging

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import SQLAlchemyError

from errors import DatabaseError

logger = logging.getLogger(__name__)

db = SQLAlchemy()


def init_db(app):
    db.init_app(app)
    import models  # noqa: F401  (registra as tabelas antes do create_all)
    with app.app_context():
        db.create_all()


def commit_or_raise(message):
    """Confirma a transação; em falha desfaz e levanta DatabaseError com a mensagem do caso de uso."""
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        logger.exception(message)
        raise DatabaseError(message)
