from sqlalchemy import select

from config.constants import DEFAULT_CATEGORY_COLOR
from database import commit_or_raise, db
from utils.dates import utcnow


class Category(db.Model):
    __tablename__ = 'categories'

    CREATE_ERROR = 'Erro ao criar categoria'
    UPDATE_ERROR = 'Erro ao atualizar'
    DELETE_ERROR = 'Erro ao deletar'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=True)
    color = db.Column(db.String(7), default=DEFAULT_CATEGORY_COLOR)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'color': self.color,
            'created_at': str(self.created_at),
        }

    @classmethod
    def get(cls, category_id):
        return db.session.get(cls, category_id)

    @classmethod
    def list_all(cls):
        return db.session.execute(select(cls).order_by(cls.id)).scalars().all()

    @classmethod
    def create(cls, name, description, color):
        category = cls(name=name, description=description, color=color)
        db.session.add(category)
        commit_or_raise(cls.CREATE_ERROR)
        return category

    def update(self, fields):
        for attribute in ('name', 'description', 'color'):
            if attribute in fields:
                setattr(self, attribute, fields[attribute])
        commit_or_raise(self.UPDATE_ERROR)

    def delete(self):
        db.session.delete(self)
        commit_or_raise(self.DELETE_ERROR)
