from sqlalchemy import delete, select
from werkzeug.security import check_password_hash, generate_password_hash

from config.constants import DEFAULT_ROLE
from database import commit_or_raise, db
from models.legacy_password import is_legacy_hash, matches_legacy_hash
from models.task import Task
from utils.dates import utcnow


class User(db.Model):
    __tablename__ = 'users'

    CREATE_ERROR = 'Erro ao criar usuário'
    UPDATE_ERROR = 'Erro ao atualizar'
    DELETE_ERROR = 'Erro ao deletar'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    # --- senha
    def set_password(self, password):
        self.password = generate_password_hash(password)

    def check_password(self, password):
        if is_legacy_hash(self.password):
            return matches_legacy_hash(self.password, password)
        return check_password_hash(self.password, password)

    def needs_password_upgrade(self):
        return is_legacy_hash(self.password)

    def upgrade_password(self, password):
        self.set_password(password)
        commit_or_raise(self.UPDATE_ERROR)

    # --- consultas
    @classmethod
    def get(cls, user_id):
        return db.session.get(cls, user_id)

    @classmethod
    def find_by_email(cls, email):
        return db.session.execute(select(cls).where(cls.email == email)).scalars().first()

    @classmethod
    def email_taken(cls, email, exclude_id=None):
        existing = cls.find_by_email(email)
        return existing is not None and existing.id != exclude_id

    @classmethod
    def list_all(cls):
        return db.session.execute(select(cls).order_by(cls.id)).scalars().all()

    # --- escrita
    @classmethod
    def create(cls, name, email, password, role):
        user = cls(name=name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        commit_or_raise(cls.CREATE_ERROR)
        return user

    def update(self, fields):
        for attribute in ('name', 'email', 'role', 'active'):
            if attribute in fields:
                setattr(self, attribute, fields[attribute])
        if 'password' in fields:
            self.set_password(fields['password'])
        commit_or_raise(self.UPDATE_ERROR)

    def delete_with_tasks(self):
        """Remove o usuário e as tasks dele numa única transação."""
        db.session.execute(delete(Task).where(Task.user_id == self.id))
        db.session.delete(self)
        commit_or_raise(self.DELETE_ERROR)
