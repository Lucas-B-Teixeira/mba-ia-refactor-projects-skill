import logging

from config.constants import (
    DEFAULT_PRIORITY,
    DEFAULT_STATUS,
    STATUS_CANCELLED,
    STATUS_DONE,
    STATUS_IN_PROGRESS,
    STATUS_PENDING,
)
from controllers import validators
from errors import NotFoundError, ValidationError
from models import Category, Task, User
from utils.metrics import completion_rate

logger = logging.getLogger(__name__)

TASK_NOT_FOUND = 'Task não encontrada'


def _find_task(task_id):
    task = Task.get(task_id)
    if not task:
        raise NotFoundError(TASK_NOT_FOUND)
    return task


def _ensure_user_exists(user_id):
    if user_id and not User.get(user_id):
        raise NotFoundError('Usuário não encontrado')


def _ensure_category_exists(category_id):
    if category_id and not Category.get(category_id):
        raise NotFoundError('Categoria não encontrada')


def _parse_int_filter(value, error_message):
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        raise ValidationError(error_message)


def list_tasks():
    result = []
    for task in Task.list_with_relations():
        data = task.to_dict(with_overdue=True)
        data['user_name'] = task.user.name if task.user else None
        data['category_name'] = task.category.name if task.category else None
        result.append(data)
    return result


def get_task(task_id):
    return _find_task(task_id).to_dict(with_overdue=True)


def create_task(data):
    validators.require_body(data)

    title = data.get('title')
    if not title:
        raise ValidationError('Título é obrigatório')
    validators.validate_title(title)

    status = validators.validate_status(data.get('status', DEFAULT_STATUS))
    priority = validators.validate_priority(data.get('priority', DEFAULT_PRIORITY))
    user_id = data.get('user_id')
    category_id = data.get('category_id')
    _ensure_user_exists(user_id)
    _ensure_category_exists(category_id)

    fields = {
        'title': title,
        'description': data.get('description', ''),
        'status': status,
        'priority': priority,
        'user_id': user_id,
        'category_id': category_id,
    }
    if data.get('due_date'):
        fields['due_date'] = validators.parse_due_date(
            data['due_date'], 'Formato de data inválido. Use YYYY-MM-DD')
    if data.get('tags'):
        fields['tags'] = validators.normalize_tags(data['tags'])

    task = Task.create(**fields)
    logger.info('Task criada: %s - %s', task.id, task.title)
    return task.to_dict()


def update_task(task_id, data):
    task = _find_task(task_id)
    validators.require_body(data)

    changes = {}
    if 'title' in data:
        changes['title'] = validators.validate_title(data['title'])
    if 'description' in data:
        changes['description'] = data['description']
    if 'status' in data:
        changes['status'] = validators.validate_status(data['status'])
    if 'priority' in data:
        changes['priority'] = validators.validate_priority(data['priority'])
    if 'user_id' in data:
        _ensure_user_exists(data['user_id'])
        changes['user_id'] = data['user_id']
    if 'category_id' in data:
        _ensure_category_exists(data['category_id'])
        changes['category_id'] = data['category_id']
    if 'due_date' in data:
        due_date = data['due_date']
        changes['due_date'] = (
            validators.parse_due_date(due_date, 'Formato de data inválido') if due_date else None
        )
    if 'tags' in data:
        changes['tags'] = validators.normalize_tags(data['tags'])

    task.update(**changes)
    logger.info('Task atualizada: %s', task.id)
    return task.to_dict()


def delete_task(task_id):
    task = _find_task(task_id)
    task.delete()
    logger.info('Task deletada: %s', task_id)
    return {'message': 'Task deletada com sucesso'}


def search_tasks(args):
    priority = _parse_int_filter(args.get('priority', ''), 'Prioridade inválida')
    user_id = _parse_int_filter(args.get('user_id', ''), 'user_id inválido')
    tasks = Task.search(
        text=args.get('q', ''),
        status=args.get('status', ''),
        priority=priority,
        user_id=user_id,
    )
    return [task.to_dict() for task in tasks]


def task_stats():
    total = Task.count()
    by_status = Task.count_by_status()
    done = by_status.get(STATUS_DONE, 0)
    return {
        'total': total,
        'pending': by_status.get(STATUS_PENDING, 0),
        'in_progress': by_status.get(STATUS_IN_PROGRESS, 0),
        'done': done,
        'cancelled': by_status.get(STATUS_CANCELLED, 0),
        'overdue': Task.count_overdue(),
        'completion_rate': completion_rate(done, total),
    }
