import logging

from controllers.validators import validate_category_payload
from errors import NotFoundError
from models.category import Category
from models.task import Task

logger = logging.getLogger(__name__)

CATEGORY_NOT_FOUND = 'Categoria não encontrada'


class CategoryController:
    @staticmethod
    def _get_or_404(category_id):
        category = Category.get(category_id)
        if not category:
            raise NotFoundError(CATEGORY_NOT_FOUND)
        return category

    def list_all(self):
        task_counts = Task.count_grouped_by(Task.category_id)
        result = []
        for category in Category.list_all():
            data = category.to_dict()
            data['task_count'] = task_counts.get(category.id, 0)
            result.append(data)
        return result

    def create(self, data):
        fields = validate_category_payload(data, partial=False)
        category = Category.create(**fields)
        logger.info('Categoria criada: %s', category.id)
        return category.to_dict()

    def update(self, category_id, data):
        category = self._get_or_404(category_id)
        category.update(validate_category_payload(data, partial=True))
        return category.to_dict()

    def delete(self, category_id):
        category = self._get_or_404(category_id)
        category.delete()
        logger.info('Categoria deletada: %s', category_id)
        return {'message': 'Categoria deletada'}
