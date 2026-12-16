from config.constants import (
    HIGH_PRIORITY_MAX,
    PRIORITY_LABELS,
    RECENT_ACTIVITY_DAYS,
    STATUS_CANCELLED,
    STATUS_DONE,
    STATUS_IN_PROGRESS,
    STATUS_PENDING,
)
from errors import NotFoundError
from models import Category, Task, User
from utils.clock import utcnow
from utils.metrics import completion_rate


def summary_report():
    now = utcnow()
    by_status = Task.count_by_status()
    by_priority = Task.count_by_priority()
    status_by_user = Task.count_by_user_and_status()

    overdue_tasks = [
        {
            'id': task.id,
            'title': task.title,
            'due_date': str(task.due_date),
            'days_overdue': (now - task.due_date).days,
        }
        for task in Task.list_overdue()
    ]

    user_stats = []
    for user in User.list_all():
        user_statuses = status_by_user.get(user.id, {})
        total = sum(user_statuses.values())
        completed = user_statuses.get(STATUS_DONE, 0)
        user_stats.append({
            'user_id': user.id,
            'user_name': user.name,
            'total_tasks': total,
            'completed_tasks': completed,
            'completion_rate': completion_rate(completed, total),
        })

    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks': Task.count(),
            'total_users': User.count(),
            'total_categories': Category.count(),
        },
        'tasks_by_status': {
            'pending': by_status.get(STATUS_PENDING, 0),
            'in_progress': by_status.get(STATUS_IN_PROGRESS, 0),
            'done': by_status.get(STATUS_DONE, 0),
            'cancelled': by_status.get(STATUS_CANCELLED, 0),
        },
        'tasks_by_priority': {
            label: by_priority.get(priority, 0) for priority, label in PRIORITY_LABELS.items()
        },
        'overdue': {
            'count': len(overdue_tasks),
            'tasks': overdue_tasks,
        },
        'recent_activity': {
            'tasks_created_last_7_days': Task.count_created_in_last_days(RECENT_ACTIVITY_DAYS),
            'tasks_completed_last_7_days': Task.count_done_in_last_days(RECENT_ACTIVITY_DAYS),
        },
        'user_productivity': user_stats,
    }


def user_report(user_id):
    user = User.get(user_id)
    if not user:
        raise NotFoundError('Usuário não encontrado')

    tasks = Task.list_by_user(user_id)
    total = len(tasks)
    done = sum(1 for task in tasks if task.status == STATUS_DONE)

    return {
        'user': {
            'id': user.id,
            'name': user.name,
            'email': user.email,
        },
        'statistics': {
            'total_tasks': total,
            'done': done,
            'pending': sum(1 for task in tasks if task.status == STATUS_PENDING),
            'in_progress': sum(1 for task in tasks if task.status == STATUS_IN_PROGRESS),
            'cancelled': sum(1 for task in tasks if task.status == STATUS_CANCELLED),
            'overdue': sum(1 for task in tasks if task.is_overdue()),
            'high_priority': sum(1 for task in tasks if task.priority <= HIGH_PRIORITY_MAX),
            'completion_rate': completion_rate(done, total),
        },
    }
