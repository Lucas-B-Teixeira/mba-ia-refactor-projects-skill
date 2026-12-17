import logging

from config.constants import DEFAULT_ROLE
from controllers.validators import validate_user_payload
from errors import ConflictError, NotFoundError
from models.task import Task
from models.user import User
from services.permissions import ensure_admin, ensure_self_or_admin

logger = logging.getLogger(__name__)

USER_NOT_FOUND = 'Usuário não encontrado'
EMAIL_TAKEN = 'Email já cadastrado'
ADMIN_ONLY_FIELDS = ('role', 'active')


class UserController:
    @staticmethod
    def _get_or_404(user_id):
        user = User.get(user_id)
        if not user:
            raise NotFoundError(USER_NOT_FOUND)
        return user

    def list_all(self, current_user):
        ensure_admin(current_user)
        task_counts = Task.count_grouped_by(Task.user_id)
        result = []
        for user in User.list_all():
            data = user.to_dict()
            data['task_count'] = task_counts.get(user.id, 0)
            result.append(data)
        return result

    def get(self, user_id, current_user):
        ensure_self_or_admin(current_user, user_id)
        user = self._get_or_404(user_id)
        data = user.to_dict()
        data['tasks'] = [task.to_dict() for task in Task.list_by_user(user_id)]
        return data

    def list_tasks(self, user_id, current_user):
        ensure_self_or_admin(current_user, user_id)
        self._get_or_404(user_id)
        return [task.to_summary_dict() for task in Task.list_by_user(user_id)]

    def create(self, data, current_user):
        fields = validate_user_payload(data, partial=False)
        if User.email_taken(fields['email']):
            raise ConflictError(EMAIL_TAKEN)
        if fields['role'] != DEFAULT_ROLE:
            ensure_admin(current_user)
        user = User.create(**fields)
        logger.info('Usuário criado: %s', user.id)
        return user.to_dict()

    def update(self, user_id, data, current_user):
        ensure_self_or_admin(current_user, user_id)
        user = self._get_or_404(user_id)
        if isinstance(data, dict) and any(field in data for field in ADMIN_ONLY_FIELDS):
            ensure_admin(current_user)
        fields = validate_user_payload(data, partial=True)
        if 'email' in fields and User.email_taken(fields['email'], exclude_id=user_id):
            raise ConflictError(EMAIL_TAKEN)
        user.update(fields)
        return user.to_dict()

    def delete(self, user_id):
        user = self._get_or_404(user_id)
        user.delete_with_tasks()
        logger.info('Usuário deletado: %s', user_id)
        return {'message': 'Usuário deletado com sucesso'}
