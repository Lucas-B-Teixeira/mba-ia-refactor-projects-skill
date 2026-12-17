from datetime import timedelta

from config.constants import (
    HIGH_PRIORITY_THRESHOLD,
    PRIORITY_LABELS,
    RECENT_ACTIVITY_DAYS,
    TASK_STATUS_CANCELLED,
    TASK_STATUS_DONE,
    TASK_STATUS_IN_PROGRESS,
    TASK_STATUS_PENDING,
    TASK_STATUSES,
)
from errors import NotFoundError
from models.category import Category
from models.task import Task
from models.user import User
from services.permissions import ensure_admin, ensure_self_or_admin
from utils.calculations import calculate_percentage
from utils.dates import utcnow


class ReportController:
    @staticmethod
    def _user_productivity():
        tasks_by_user = Task.count_by_user_and_status()
        productivity = []
        for user in User.list_all():
            status_counts = tasks_by_user.get(user.id, {})
            total = sum(status_counts.values())
            completed = status_counts.get(TASK_STATUS_DONE, 0)
            productivity.append({
                'user_id': user.id,
                'user_name': user.name,
                'total_tasks': total,
                'completed_tasks': completed,
                'completion_rate': calculate_percentage(completed, total),
            })
        return productivity

    @staticmethod
    def _overdue_section(now):
        overdue_tasks = Task.list_overdue(now)
        return {
            'count': len(overdue_tasks),
            'tasks': [
                {
                    'id': task.id,
                    'title': task.title,
                    'due_date': str(task.due_date),
                    'days_overdue': (now - task.due_date).days,
                }
                for task in overdue_tasks
            ],
        }

    def summary(self, current_user):
        ensure_admin(current_user)
        now = utcnow()
        by_status = Task.count_grouped_by(Task.status)
        by_priority = Task.count_grouped_by(Task.priority)
        since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
        user_productivity = self._user_productivity()

        return {
            'generated_at': str(now),
            'overview': {
                'total_tasks': Task.count_all(),
                'total_users': len(user_productivity),
                'total_categories': len(Category.list_all()),
            },
            'tasks_by_status': {status: by_status.get(status, 0) for status in TASK_STATUSES},
            'tasks_by_priority': {
                label: by_priority.get(priority, 0) for priority, label in PRIORITY_LABELS.items()
            },
            'overdue': self._overdue_section(now),
            'recent_activity': {
                'tasks_created_last_7_days': Task.count_created_since(since),
                'tasks_completed_last_7_days': Task.count_done_since(since),
            },
            'user_productivity': user_productivity,
        }

    def user_report(self, user_id, current_user):
        ensure_self_or_admin(current_user, user_id)
        user = User.get(user_id)
        if not user:
            raise NotFoundError('Usuário não encontrado')

        tasks = Task.list_by_user(user_id)
        total = len(tasks)
        done = sum(1 for task in tasks if task.status == TASK_STATUS_DONE)
        return {
            'user': {'id': user.id, 'name': user.name, 'email': user.email},
            'statistics': {
                'total_tasks': total,
                'done': done,
                'pending': sum(1 for task in tasks if task.status == TASK_STATUS_PENDING),
                'in_progress': sum(1 for task in tasks if task.status == TASK_STATUS_IN_PROGRESS),
                'cancelled': sum(1 for task in tasks if task.status == TASK_STATUS_CANCELLED),
                'overdue': sum(1 for task in tasks if task.is_overdue()),
                'high_priority': sum(1 for task in tasks if task.priority <= HIGH_PRIORITY_THRESHOLD),
                'completion_rate': calculate_percentage(done, total),
            },
        }
