import hashlib
import hmac
import re

from sqlalchemy import func, select
from werkzeug.security import check_password_hash, generate_password_hash

from config.constants import DEFAULT_ROLE
from database import commit_or_raise, db
from utils.clock import utcnow

# Hashes antigos (hex de 32 caracteres) continuam aceitos no login e são regravados com o hash novo.
_LEGACY_HASH_PATTERN = re.compile(r'^[0-9a-f]{32}$')


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    tasks = db.relationship('Task', back_populates='user', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def uses_legacy_hash(self):
        return bool(_LEGACY_HASH_PATTERN.match(self.password or ''))

    def check_password(self, password):
        if self.uses_legacy_hash():
            legacy_digest = hashlib.md5(password.encode()).hexdigest()
            return hmac.compare_digest(self.password, legacy_digest)
        return check_password_hash(self.password, password)

    @classmethod
    def get(cls, user_id):
        return db.session.get(cls, user_id)

    @classmethod
    def get_by_email(cls, email):
        return db.session.execute(select(cls).filter_by(email=email)).scalars().first()

    @classmethod
    def list_all(cls):
        return db.session.execute(select(cls).order_by(cls.id)).scalars().all()

    @classmethod
    def create(cls, name, email, password, role):
        user = cls(name=name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        commit_or_raise('Erro ao criar usuário')
        return user

    def save(self, error_message='Erro ao atualizar'):
        commit_or_raise(error_message)

    def delete(self):
        """Remove o usuário e suas tasks na mesma transação (cascade do relacionamento)."""
        db.session.delete(self)
        commit_or_raise('Erro ao deletar')

    @classmethod
    def count(cls):
        return db.session.scalar(select(func.count(cls.id)))
