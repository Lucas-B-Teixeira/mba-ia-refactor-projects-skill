"""Popula o banco com usuários, categorias e tasks de exemplo.

Uso: SEED_PASSWORD=<senha> python seed.py
A senha informada em SEED_PASSWORD vale para os três usuários de exemplo.
"""
import logging
import os
import sys
from datetime import timedelta

from sqlalchemy import delete

from app import create_app
from config.constants import (
    MIN_PASSWORD_LENGTH,
    ROLE_ADMIN,
    ROLE_MANAGER,
    ROLE_USER,
    TASK_STATUS_CANCELLED,
    TASK_STATUS_DONE,
    TASK_STATUS_IN_PROGRESS,
    TASK_STATUS_PENDING,
)
from database import commit_or_raise, db
from models.category import Category
from models.task import Task
from models.user import User
from utils.dates import utcnow

logger = logging.getLogger(__name__)

SEED_PASSWORD_VARIABLE = 'SEED_PASSWORD'

USERS = [
    {'name': 'João Silva', 'email': 'joao@email.com', 'role': ROLE_ADMIN},
    {'name': 'Maria Santos', 'email': 'maria@email.com', 'role': ROLE_USER},
    {'name': 'Pedro Oliveira', 'email': 'pedro@email.com', 'role': ROLE_MANAGER},
]

CATEGORIES = [
    {'name': 'Backend', 'description': 'Tarefas de backend', 'color': '#3498db'},
    {'name': 'Frontend', 'description': 'Tarefas de frontend', 'color': '#2ecc71'},
    {'name': 'DevOps', 'description': 'Tarefas de infraestrutura', 'color': '#e74c3c'},
    {'name': 'Bug', 'description': 'Correção de bugs', 'color': '#e67e22'},
]

# user e category são índices (0-based) em USERS e CATEGORIES; due_in_days é relativo a hoje.
TASKS = [
    {'title': 'Implementar autenticação JWT', 'description': 'Adicionar autenticação real com JWT', 'status': TASK_STATUS_PENDING, 'priority': 1, 'user': 0, 'category': 0, 'due_in_days': -3},
    {'title': 'Criar tela de login', 'description': 'Tela de login responsiva', 'status': TASK_STATUS_IN_PROGRESS, 'priority': 2, 'user': 1, 'category': 1, 'due_in_days': 5},
    {'title': 'Configurar CI/CD', 'description': 'Pipeline com GitHub Actions', 'status': TASK_STATUS_DONE, 'priority': 2, 'user': 2, 'category': 2, 'tags': 'devops,ci,github'},
    {'title': 'Corrigir bug no filtro de busca', 'description': 'Filtro não funciona com caracteres especiais', 'status': TASK_STATUS_PENDING, 'priority': 1, 'user': 0, 'category': 3, 'due_in_days': -1},
    {'title': 'Adicionar paginação na API', 'description': 'Endpoints retornam todos os registros', 'status': TASK_STATUS_PENDING, 'priority': 3, 'user': 0, 'category': 0, 'due_in_days': 10},
    {'title': 'Escrever testes unitários', 'description': 'Cobertura mínima de 80%', 'status': TASK_STATUS_PENDING, 'priority': 2, 'user': 1, 'category': 0},
    {'title': 'Documentar API com Swagger', 'description': 'Gerar documentação automática', 'status': TASK_STATUS_CANCELLED, 'priority': 4, 'user': 2, 'category': 0},
    {'title': 'Refatorar models', 'description': 'Melhorar organização dos models', 'status': TASK_STATUS_IN_PROGRESS, 'priority': 3, 'user': 1, 'category': 0, 'tags': 'refactor,tech-debt'},
    {'title': 'Configurar monitoramento', 'description': 'Prometheus + Grafana', 'status': TASK_STATUS_PENDING, 'priority': 4, 'user': 2, 'category': 2, 'due_in_days': 20},
    {'title': 'Melhorar validações de input', 'description': 'Usar marshmallow ou pydantic', 'status': TASK_STATUS_PENDING, 'priority': 3, 'user': 0, 'category': 0, 'tags': 'improvement,validation'},
]


def read_seed_password():
    password = os.environ.get(SEED_PASSWORD_VARIABLE, '')
    if len(password) < MIN_PASSWORD_LENGTH:
        raise SystemExit(
            f'Defina {SEED_PASSWORD_VARIABLE} com no mínimo {MIN_PASSWORD_LENGTH} caracteres '
            'para criar os usuários de exemplo.'
        )
    return password


def seed_data(password):
    now = utcnow()

    db.session.execute(delete(Task))
    db.session.execute(delete(User))
    db.session.execute(delete(Category))
    commit_or_raise('Erro ao limpar o banco')

    users = []
    for user_data in USERS:
        user = User(**user_data)
        user.set_password(password)
        users.append(user)
    categories = [Category(**category_data) for category_data in CATEGORIES]
    db.session.add_all(users + categories)
    commit_or_raise('Erro ao criar usuários e categorias')

    for task_data in TASKS:
        fields = {
            key: value for key, value in task_data.items()
            if key not in ('user', 'category', 'due_in_days')
        }
        fields['user_id'] = users[task_data['user']].id
        fields['category_id'] = categories[task_data['category']].id
        if 'due_in_days' in task_data:
            fields['due_date'] = now + timedelta(days=task_data['due_in_days'])
        db.session.add(Task(**fields))
    commit_or_raise('Erro ao criar tasks')

    logger.info('Seed concluído com sucesso!')
    logger.info('  %s usuários', len(users))
    logger.info('  %s categorias', len(categories))
    logger.info('  %s tasks', Task.count_all())


def main():
    password = read_seed_password()
    app = create_app()
    with app.app_context():
        seed_data(password)


if __name__ == '__main__':
    sys.exit(main())
