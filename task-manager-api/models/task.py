from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from config.constants import (
    DEFAULT_PRIORITY,
    DEFAULT_TASK_STATUS,
    TAGS_SEPARATOR,
    TASK_CLOSED_STATUSES,
    TASK_STATUS_DONE,
)
from database import commit_or_raise, db
from utils.dates import utcnow


class Task(db.Model):
    __tablename__ = 'tasks'

    CREATE_ERROR = 'Erro ao criar task'
    UPDATE_ERROR = 'Erro ao atualizar'
    DELETE_ERROR = 'Erro ao deletar'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=DEFAULT_TASK_STATUS)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', backref='tasks')
    category = db.relationship('Category', backref='tasks')

    # --- regras da entidade
    def is_overdue(self, now=None):
        if not self.due_date or self.status in TASK_CLOSED_STATUSES:
            return False
        return self.due_date < (now or utcnow())

    # --- serialização
    def to_dict(self, with_overdue=False):
        data = {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'user_id': self.user_id,
            'category_id': self.category_id,
            'created_at': str(self.created_at),
            'updated_at': str(self.updated_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'tags': self.tags.split(TAGS_SEPARATOR) if self.tags else [],
        }
        if with_overdue:
            data['overdue'] = self.is_overdue()
        return data

    def to_listing_dict(self):
        """Task com atraso e nomes do usuário e da categoria (exige relações já carregadas)."""
        data = self.to_dict(with_overdue=True)
        data['user_name'] = self.user.name if self.user else None
        data['category_name'] = self.category.name if self.category else None
        return data

    def to_summary_dict(self):
        """Visão resumida usada na listagem de tasks de um usuário."""
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'created_at': str(self.created_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'overdue': self.is_overdue(),
        }

    # --- consultas
    @classmethod
    def get(cls, task_id):
        return db.session.get(cls, task_id)

    @classmethod
    def list_with_relations(cls):
        statement = (
            select(cls)
            .options(joinedload(cls.user), joinedload(cls.category))
            .order_by(cls.id)
        )
        return db.session.execute(statement).scalars().unique().all()

    @classmethod
    def list_by_user(cls, user_id):
        return db.session.execute(
            select(cls).where(cls.user_id == user_id).order_by(cls.id)
        ).scalars().all()

    @classmethod
    def search(cls, text=None, status=None, priority=None, user_id=None):
        conditions = []
        if text:
            pattern = f'%{text}%'
            conditions.append(db.or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            conditions.append(cls.status == status)
        if priority is not None:
            conditions.append(cls.priority == priority)
        if user_id is not None:
            conditions.append(cls.user_id == user_id)
        statement = select(cls).where(*conditions).order_by(cls.id)
        return db.session.execute(statement).scalars().all()

    @classmethod
    def list_overdue(cls, now=None):
        statement = (
            select(cls)
            .where(
                cls.due_date.is_not(None),
                cls.due_date < (now or utcnow()),
                cls.status.not_in(TASK_CLOSED_STATUSES),
            )
            .order_by(cls.id)
        )
        return db.session.execute(statement).scalars().all()

    @classmethod
    def count_all(cls):
        return db.session.scalar(select(func.count(cls.id)))

    @classmethod
    def count_grouped_by(cls, column):
        """Contagem de tasks por valor da coluna, numa única query: {valor: quantidade}."""
        rows = db.session.execute(select(column, func.count(cls.id)).group_by(column)).all()
        return dict(rows)

    @classmethod
    def count_created_since(cls, moment):
        return db.session.scalar(select(func.count(cls.id)).where(cls.created_at >= moment))

    @classmethod
    def count_done_since(cls, moment):
        return db.session.scalar(
            select(func.count(cls.id)).where(cls.status == TASK_STATUS_DONE, cls.updated_at >= moment)
        )

    @classmethod
    def count_by_user_and_status(cls):
        """{user_id: {status: quantidade}} numa única query."""
        rows = db.session.execute(
            select(cls.user_id, cls.status, func.count(cls.id)).group_by(cls.user_id, cls.status)
        ).all()
        result = {}
        for user_id, status, total in rows:
            result.setdefault(user_id, {})[status] = total
        return result

    # --- escrita
    @classmethod
    def create(cls, **fields):
        task = cls(**fields)
        db.session.add(task)
        commit_or_raise(cls.CREATE_ERROR)
        return task

    def update(self, fields):
        for attribute, value in fields.items():
            setattr(self, attribute, value)
        self.updated_at = utcnow()
        commit_or_raise(self.UPDATE_ERROR)

    def delete(self):
        db.session.delete(self)
        commit_or_raise(self.DELETE_ERROR)
