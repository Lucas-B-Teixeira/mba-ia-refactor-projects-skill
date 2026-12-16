from config.constants import DEFAULT_CATEGORY_COLOR
from controllers import validators
from errors import NotFoundError, ValidationError
from models import Category, Task

CATEGORY_NOT_FOUND = 'Categoria não encontrada'


def _find_category(category_id):
    category = Category.get(category_id)
    if not category:
        raise NotFoundError(CATEGORY_NOT_FOUND)
    return category


def list_categories():
    task_counts = Task.count_by_category()
    result = []
    for category in Category.list_all():
        data = category.to_dict()
        data['task_count'] = task_counts.get(category.id, 0)
        result.append(data)
    return result


def create_category(data):
    validators.require_body(data)
    name = data.get('name')
    if not name:
        raise ValidationError('Nome é obrigatório')
    category = Category.create(
        name=name,
        description=data.get('description', ''),
        color=data.get('color', DEFAULT_CATEGORY_COLOR),
    )
    return category.to_dict()


def update_category(category_id, data):
    category = _find_category(category_id)
    validators.require_json_object(data)
    for field in ('name', 'description', 'color'):
        if field in data:
            setattr(category, field, data[field])
    category.save()
    return category.to_dict()


def delete_category(category_id):
    category = _find_category(category_id)
    category.delete()
    return {'message': 'Categoria deletada'}
