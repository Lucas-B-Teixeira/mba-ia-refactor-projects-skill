from datetime import timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.orm import joinedload

from config.constants import DEFAULT_PRIORITY, DEFAULT_STATUS, FINISHED_STATUSES, STATUS_DONE
from database import commit_or_raise, db
from utils.clock import utcnow


class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=DEFAULT_STATUS)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', back_populates='tasks')
    category = db.relationship('Category', back_populates='tasks')

    # ---- serialização e regras da entidade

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
            'tags': self.tags.split(',') if self.tags else [],
        }
        if with_overdue:
            data['overdue'] = self.is_overdue()
        return data

    def to_summary_dict(self):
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

    def is_overdue(self):
        return bool(
            self.due_date
            and self.due_date < utcnow()
            and self.status not in FINISHED_STATUSES
        )

    # ---- consultas

    @classmethod
    def get(cls, task_id):
        return db.session.get(cls, task_id)

    @classmethod
    def list_with_relations(cls):
        stmt = (
            select(cls)
            .options(joinedload(cls.user), joinedload(cls.category))
            .order_by(cls.id)
        )
        return db.session.execute(stmt).scalars().all()

    @classmethod
    def list_by_user(cls, user_id):
        stmt = select(cls).filter_by(user_id=user_id).order_by(cls.id)
        return db.session.execute(stmt).scalars().all()

    @classmethod
    def search(cls, text='', status='', priority=None, user_id=None):
        stmt = select(cls)
        if text:
            pattern = f'%{text}%'
            stmt = stmt.where(or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            stmt = stmt.where(cls.status == status)
        if priority is not None:
            stmt = stmt.where(cls.priority == priority)
        if user_id is not None:
            stmt = stmt.where(cls.user_id == user_id)
        return db.session.execute(stmt.order_by(cls.id)).scalars().all()

    @classmethod
    def count(cls):
        return db.session.scalar(select(func.count(cls.id)))

    @classmethod
    def count_by_status(cls):
        rows = db.session.execute(select(cls.status, func.count(cls.id)).group_by(cls.status)).all()
        return dict(rows)

    @classmethod
    def count_by_priority(cls):
        rows = db.session.execute(select(cls.priority, func.count(cls.id)).group_by(cls.priority)).all()
        return dict(rows)

    @classmethod
    def count_by_user_and_status(cls):
        """Devolve {user_id: {status: quantidade}} numa única query."""
        rows = db.session.execute(
            select(cls.user_id, cls.status, func.count(cls.id))
            .where(cls.user_id.is_not(None))
            .group_by(cls.user_id, cls.status)
        ).all()
        result = {}
        for user_id, status, total in rows:
            result.setdefault(user_id, {})[status] = total
        return result

    @classmethod
    def count_by_category(cls):
        rows = db.session.execute(
            select(cls.category_id, func.count(cls.id))
            .where(cls.category_id.is_not(None))
            .group_by(cls.category_id)
        ).all()
        return dict(rows)

    @classmethod
    def count_by_user(cls):
        rows = db.session.execute(
            select(cls.user_id, func.count(cls.id))
            .where(cls.user_id.is_not(None))
            .group_by(cls.user_id)
        ).all()
        return dict(rows)

    @classmethod
    def _overdue_condition(cls):
        return (cls.due_date.is_not(None)) & (cls.due_date < utcnow()) & (cls.status.not_in(FINISHED_STATUSES))

    @classmethod
    def count_overdue(cls):
        return db.session.scalar(select(func.count(cls.id)).where(cls._overdue_condition()))

    @classmethod
    def list_overdue(cls):
        return db.session.execute(select(cls).where(cls._overdue_condition()).order_by(cls.id)).scalars().all()

    @classmethod
    def count_created_in_last_days(cls, days):
        since = utcnow() - timedelta(days=days)
        return db.session.scalar(select(func.count(cls.id)).where(cls.created_at >= since))

    @classmethod
    def count_done_in_last_days(cls, days):
        since = utcnow() - timedelta(days=days)
        stmt = select(func.count(cls.id)).where(cls.status == STATUS_DONE, cls.updated_at >= since)
        return db.session.scalar(stmt)

    # ---- escrita

    @classmethod
    def create(cls, **fields):
        task = cls(**fields)
        db.session.add(task)
        commit_or_raise('Erro ao criar task')
        return task

    def update(self, **fields):
        for name, value in fields.items():
            setattr(self, name, value)
        self.updated_at = utcnow()
        commit_or_raise('Erro ao atualizar')

    def delete(self):
        db.session.delete(self)
        commit_or_raise('Erro ao deletar')
