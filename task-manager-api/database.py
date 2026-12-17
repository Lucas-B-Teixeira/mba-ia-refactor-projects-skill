import logging

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import SQLAlchemyError

from errors import DatabaseError

logger = logging.getLogger(__name__)

db = SQLAlchemy()


def commit_or_raise(error_message):
    """Confirma a transação; em falha faz rollback e levanta DatabaseError com a mensagem dada."""
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        logger.exception(error_message)
        raise DatabaseError(error_message)
