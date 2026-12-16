import logging

from config.constants import ADMIN_REQUIRED_MESSAGE, DEFAULT_ROLE
from controllers import validators
from errors import ConflictError, DatabaseError, ForbiddenError, NotFoundError, UnauthorizedError, ValidationError
from models import Task, User

logger = logging.getLogger(__name__)

USER_NOT_FOUND = 'Usuário não encontrado'


def _find_user(user_id):
    user = User.get(user_id)
    if not user:
        raise NotFoundError(USER_NOT_FOUND)
    return user


def _ensure_email_available(email, current_user_id=None):
    existing = User.get_by_email(email)
    if existing and existing.id != current_user_id:
        raise ConflictError('Email já cadastrado')


def list_users():
    task_counts = Task.count_by_user()
    result = []
    for user in User.list_all():
        data = user.to_dict()
        data['task_count'] = task_counts.get(user.id, 0)
        result.append(data)
    return result


def get_user(user_id):
    user = _find_user(user_id)
    data = user.to_dict()
    data['tasks'] = [task.to_dict() for task in Task.list_by_user(user_id)]
    return data


def create_user(data, is_admin):
    validators.require_body(data)

    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    role = data.get('role', DEFAULT_ROLE)

    if not name:
        raise ValidationError('Nome é obrigatório')
    if not email:
        raise ValidationError('Email é obrigatório')
    if not password:
        raise ValidationError('Senha é obrigatória')
    validators.validate_text(name, 'Nome inválido')
    validators.validate_email(email)
    validators.validate_password(password, 'Senha deve ter no mínimo 4 caracteres')
    _ensure_email_available(email)
    validators.validate_role(role)

    if role != DEFAULT_ROLE and not is_admin:
        raise ForbiddenError(ADMIN_REQUIRED_MESSAGE)

    user = User.create(name, email, password, role)
    logger.info('Usuário criado: %s - %s', user.id, user.name)
    return user.to_dict()


def update_user(user_id, data, is_admin):
    user = _find_user(user_id)
    validators.require_body(data)

    if ('role' in data or 'active' in data) and not is_admin:
        raise ForbiddenError(ADMIN_REQUIRED_MESSAGE)

    if 'name' in data:
        validators.validate_text(data['name'], 'Nome inválido')
        user.name = data['name']
    if 'email' in data:
        validators.validate_email(data['email'])
        _ensure_email_available(data['email'], current_user_id=user.id)
        user.email = data['email']
    if 'password' in data:
        validators.validate_password(data['password'], 'Senha muito curta')
        user.set_password(data['password'])
    if 'role' in data:
        user.role = validators.validate_role(data['role'])
    if 'active' in data:
        if not isinstance(data['active'], bool):
            raise ValidationError('Valor inválido para active')
        user.active = data['active']

    user.save()
    return user.to_dict()


def delete_user(user_id):
    user = _find_user(user_id)
    user.delete()
    logger.info('Usuário deletado: %s', user_id)
    return {'message': 'Usuário deletado com sucesso'}


def list_user_tasks(user_id):
    _find_user(user_id)
    return [task.to_summary_dict() for task in Task.list_by_user(user_id)]


def login(data):
    validators.require_body(data)

    email = data.get('email')
    password = data.get('password')
    if not email or not password:
        raise ValidationError('Email e senha são obrigatórios')
    if not isinstance(email, str) or not isinstance(password, str):
        raise UnauthorizedError('Credenciais inválidas')

    user = User.get_by_email(email)
    if not user or not user.check_password(password):
        raise UnauthorizedError('Credenciais inválidas')
    if not user.active:
        raise ForbiddenError('Usuário inativo')

    _upgrade_legacy_hash(user, password)
    return {
        'message': 'Login realizado com sucesso',
        'user': user.to_dict(),
        'token': 'fake-jwt-token-' + str(user.id),
    }


def _upgrade_legacy_hash(user, password):
    if not user.uses_legacy_hash():
        return
    user.set_password(password)
    try:
        user.save()
    except DatabaseError:
        logger.warning('Não foi possível regravar o hash da senha do usuário %s', user.id)
