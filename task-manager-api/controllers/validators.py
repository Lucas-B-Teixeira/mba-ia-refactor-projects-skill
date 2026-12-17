"""Validação de entrada compartilhada por criar e atualizar."""
from datetime import datetime

from config import constants as const
from errors import ValidationError

DATE_ERROR_ON_CREATE = 'Formato de data inválido. Use YYYY-MM-DD'
DATE_ERROR_ON_UPDATE = 'Formato de data inválido'
PASSWORD_ERROR_ON_CREATE = f'Senha deve ter no mínimo {const.MIN_PASSWORD_LENGTH} caracteres'
PASSWORD_ERROR_ON_UPDATE = 'Senha muito curta'


def require_payload(data):
    if not isinstance(data, dict) or not data:
        raise ValidationError('Dados inválidos')
    return data


def _parse_optional_id(value, error_message):
    if not value:
        return None
    if isinstance(value, bool):
        raise ValidationError(error_message)
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValidationError(error_message)


def parse_query_int(value, error_message):
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValidationError(error_message)


# --- tasks
def _validate_title(title, partial):
    if not partial and not title:
        raise ValidationError('Título é obrigatório')
    if not isinstance(title, str):
        raise ValidationError('Título inválido')
    if len(title) < const.MIN_TITLE_LENGTH:
        raise ValidationError('Título muito curto')
    if len(title) > const.MAX_TITLE_LENGTH:
        raise ValidationError('Título muito longo')
    return title


def _validate_status(status):
    if status not in const.TASK_STATUSES:
        raise ValidationError('Status inválido')
    return status


def _validate_priority(priority):
    if isinstance(priority, bool) or not isinstance(priority, int):
        raise ValidationError('Prioridade inválida')
    if not const.MIN_PRIORITY <= priority <= const.MAX_PRIORITY:
        raise ValidationError(
            f'Prioridade deve ser entre {const.MIN_PRIORITY} e {const.MAX_PRIORITY}'
        )
    return priority


def _validate_due_date(value, error_message):
    if not value:
        return None
    try:
        return datetime.strptime(value, const.DATE_FORMAT)
    except (TypeError, ValueError):
        raise ValidationError(error_message)


def _validate_tags(tags):
    if isinstance(tags, list):
        if not all(isinstance(tag, str) for tag in tags):
            raise ValidationError('Tags inválidas')
        return const.TAGS_SEPARATOR.join(tags)
    if tags is not None and not isinstance(tags, str):
        raise ValidationError('Tags inválidas')
    return tags


def validate_task_payload(data, partial):
    """Devolve só os campos válidos a gravar. Em criação aplica os padrões; em atualização, só o enviado."""
    require_payload(data)
    fields = {}

    if partial:
        if 'title' in data:
            fields['title'] = _validate_title(data['title'], partial=True)
        if 'description' in data:
            fields['description'] = data['description']
        if 'status' in data:
            fields['status'] = _validate_status(data['status'])
        if 'priority' in data:
            fields['priority'] = _validate_priority(data['priority'])
        if 'user_id' in data:
            fields['user_id'] = _parse_optional_id(data['user_id'], 'Usuário inválido')
        if 'category_id' in data:
            fields['category_id'] = _parse_optional_id(data['category_id'], 'Categoria inválida')
        if 'due_date' in data:
            fields['due_date'] = _validate_due_date(data['due_date'], DATE_ERROR_ON_UPDATE)
        if 'tags' in data:
            fields['tags'] = _validate_tags(data['tags'])
        return fields

    fields['title'] = _validate_title(data.get('title'), partial=False)
    fields['description'] = data.get('description', '')
    fields['status'] = _validate_status(data.get('status', const.DEFAULT_TASK_STATUS))
    fields['priority'] = _validate_priority(data.get('priority', const.DEFAULT_PRIORITY))
    fields['user_id'] = _parse_optional_id(data.get('user_id'), 'Usuário inválido')
    fields['category_id'] = _parse_optional_id(data.get('category_id'), 'Categoria inválida')
    fields['due_date'] = _validate_due_date(data.get('due_date'), DATE_ERROR_ON_CREATE)
    tags = data.get('tags')
    if tags:
        fields['tags'] = _validate_tags(tags)
    return fields


# --- users
def _validate_email(email):
    if not isinstance(email, str) or not const.EMAIL_PATTERN.match(email):
        raise ValidationError('Email inválido')
    return email


def _validate_password(password, too_short_message):
    if not isinstance(password, str):
        raise ValidationError('Senha inválida')
    if len(password) < const.MIN_PASSWORD_LENGTH:
        raise ValidationError(too_short_message)
    return password


def _validate_role(role):
    if role not in const.USER_ROLES:
        raise ValidationError('Role inválido')
    return role


def _validate_name(name):
    if not isinstance(name, str) or not name.strip():
        raise ValidationError('Nome é obrigatório')
    return name


def validate_user_payload(data, partial):
    require_payload(data)
    fields = {}

    if partial:
        if 'name' in data:
            fields['name'] = _validate_name(data['name'])
        if 'email' in data:
            fields['email'] = _validate_email(data['email'])
        if 'password' in data:
            fields['password'] = _validate_password(data['password'], PASSWORD_ERROR_ON_UPDATE)
        if 'role' in data:
            fields['role'] = _validate_role(data['role'])
        if 'active' in data:
            if not isinstance(data['active'], bool):
                raise ValidationError('Active inválido')
            fields['active'] = data['active']
        return fields

    if not data.get('name'):
        raise ValidationError('Nome é obrigatório')
    if not data.get('email'):
        raise ValidationError('Email é obrigatório')
    if not data.get('password'):
        raise ValidationError('Senha é obrigatória')
    fields['name'] = _validate_name(data['name'])
    fields['email'] = _validate_email(data['email'])
    fields['password'] = _validate_password(data['password'], PASSWORD_ERROR_ON_CREATE)
    fields['role'] = _validate_role(data.get('role', const.DEFAULT_ROLE))
    return fields


# --- categories
def _validate_color(color):
    is_hex_color = (
        isinstance(color, str)
        and len(color) == const.COLOR_LENGTH
        and color.startswith(const.COLOR_PREFIX)
    )
    if not is_hex_color:
        raise ValidationError('Cor inválida')
    return color


def validate_category_payload(data, partial):
    require_payload(data)
    fields = {}

    if partial:
        if 'name' in data:
            fields['name'] = _validate_name(data['name'])
        if 'description' in data:
            fields['description'] = data['description']
        if 'color' in data:
            fields['color'] = _validate_color(data['color'])
        return fields

    if not data.get('name'):
        raise ValidationError('Nome é obrigatório')
    fields['name'] = _validate_name(data['name'])
    fields['description'] = data.get('description', '')
    fields['color'] = _validate_color(data.get('color', const.DEFAULT_CATEGORY_COLOR))
    return fields
