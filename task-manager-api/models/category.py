from sqlalchemy import func, select

from config.constants import DEFAULT_CATEGORY_COLOR
from database import commit_or_raise, db
from utils.clock import utcnow


class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=True)
    color = db.Column(db.String(7), default=DEFAULT_CATEGORY_COLOR)
    created_at = db.Column(db.DateTime, default=utcnow)

    tasks = db.relationship('Task', back_populates='category')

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
    def count(cls):
        return db.session.scalar(select(func.count(cls.id)))

    @classmethod
    def create(cls, name, description, color):
        category = cls(name=name, description=description, color=color)
        db.session.add(category)
        commit_or_raise('Erro ao criar categoria')
        return category

    def save(self):
        commit_or_raise('Erro ao atualizar')

    def delete(self):
        db.session.delete(self)
        commit_or_raise('Erro ao deletar')
