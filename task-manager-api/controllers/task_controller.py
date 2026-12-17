import logging

from config.constants import TASK_STATUS_DONE, TASK_STATUSES
from controllers.validators import parse_query_int, validate_task_payload
from errors import ForbiddenError, NotFoundError
from models.category import Category
from models.task import Task
from models.user import User
from services.permissions import is_admin
from utils.calculations import calculate_percentage

logger = logging.getLogger(__name__)

TASK_NOT_FOUND = 'Task não encontrada'
USER_NOT_FOUND = 'Usuário não encontrado'
CATEGORY_NOT_FOUND = 'Categoria não encontrada'


class TaskController:
    def __init__(self, notification_service):
        self._notification_service = notification_service

    @staticmethod
    def _get_or_404(task_id):
        task = Task.get(task_id)
        if not task:
            raise NotFoundError(TASK_NOT_FOUND)
        return task

    @staticmethod
    def _ensure_references_exist(fields):
        if fields.get('user_id') and not User.get(fields['user_id']):
            raise NotFoundError(USER_NOT_FOUND)
        if fields.get('category_id') and not Category.get(fields['category_id']):
            raise NotFoundError(CATEGORY_NOT_FOUND)

    def _notify_assignment(self, task):
        user = User.get(task.user_id) if task.user_id else None
        if user:
            self._notification_service.notify_task_assigned(user, task)

    def list_all(self):
        return [task.to_listing_dict() for task in Task.list_with_relations()]

    def get(self, task_id):
        return self._get_or_404(task_id).to_dict(with_overdue=True)

    def create(self, data):
        fields = validate_task_payload(data, partial=False)
        self._ensure_references_exist(fields)
        task = Task.create(**fields)
        logger.info('Task criada: %s - %s', task.id, task.title)
        self._notify_assignment(task)
        return task.to_dict()

    def update(self, task_id, data):
        task = self._get_or_404(task_id)
        fields = validate_task_payload(data, partial=True)
        self._ensure_references_exist(fields)
        previous_user_id = task.user_id
        task.update(fields)
        logger.info('Task atualizada: %s', task.id)
        if task.user_id and task.user_id != previous_user_id:
            self._notify_assignment(task)
        return task.to_dict()

    def delete(self, task_id, current_user):
        task = self._get_or_404(task_id)
        if not is_admin(current_user) and task.user_id != current_user['user_id']:
            raise ForbiddenError('Acesso negado')
        task.delete()
        logger.info('Task deletada: %s', task_id)
        return {'message': 'Task deletada com sucesso'}

    def search(self, args):
        priority = args.get('priority', '')
        user_id = args.get('user_id', '')
        tasks = Task.search(
            text=args.get('q', ''),
            status=args.get('status', ''),
            priority=parse_query_int(priority, 'Prioridade inválida') if priority else None,
            user_id=parse_query_int(user_id, 'user_id inválido') if user_id else None,
        )
        return [task.to_dict() for task in tasks]

    def stats(self):
        total = Task.count_all()
        by_status = Task.count_grouped_by(Task.status)
        done = by_status.get(TASK_STATUS_DONE, 0)
        stats = {'total': total}
        for status in TASK_STATUSES:
            stats[status] = by_status.get(status, 0)
        stats['overdue'] = len(Task.list_overdue())
        stats['completion_rate'] = calculate_percentage(done, total)
        return stats
