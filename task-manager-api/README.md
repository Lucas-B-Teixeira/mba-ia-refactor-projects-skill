# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`. O código segue o padrão MVC: rotas finas, controllers com o fluxo e as regras, models com o acesso a dados, configuração lida do ambiente e tratamento de erro centralizado.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env      # ajuste os valores, se necessário
python seed.py
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (configurável por `HOST` e `PORT`). O `seed.py` popula o banco SQLite (`instance/tasks.db`) com usuários, categorias e tasks de exemplo. **Rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias.

Usuários do seed (senha → papel): `joao@email.com` / `1234` (admin), `maria@email.com` / `abcd` (user), `pedro@email.com` / `pass` (manager).

## Variáveis de ambiente

| Variável | Padrão | Descrição |
|---|---|---|
| `SECRET_KEY` | aleatória a cada boot | Chave do Flask |
| `DATABASE_URI` | `sqlite:///tasks.db` | Banco de dados |
| `DEBUG` | `false` | Modo debug do Flask |
| `HOST` / `PORT` | `127.0.0.1` / `5000` | Endereço do servidor |
| `ADMIN_API_KEY` | vazio (desabilitado) | Chave exigida no header `X-Admin-Key` para operações administrativas |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` | Gmail / 587 / vazio | Integração de e-mail (`NotificationService`) |

## Operações administrativas

Com `ADMIN_API_KEY` definida, envie `X-Admin-Key: <chave>` nas operações abaixo. Sem a chave (ou com `ADMIN_API_KEY` vazia) a API responde `403`.

- `DELETE /users/<id>`
- `POST /users` com `role` diferente de `user`
- `PUT /users/<id>` com `role` ou `active` no corpo

## Endpoints

| Método | Rota |
|---|---|
| GET | `/`, `/health` |
| GET / POST | `/tasks` |
| GET / PUT / DELETE | `/tasks/<id>` |
| GET | `/tasks/search?q=&status=&priority=&user_id=`, `/tasks/stats` |
| GET / POST | `/users` |
| GET / PUT / DELETE | `/users/<id>` |
| GET | `/users/<id>/tasks` |
| POST | `/login` |
| GET / POST | `/categories` |
| PUT / DELETE | `/categories/<id>` |
| GET | `/reports/summary`, `/reports/user/<id>` |

As respostas de usuário não incluem mais o campo `password`.

## Estrutura

```
task-manager-api/
├── app.py                  # create_app() (composition root) e boot do servidor
├── database.py             # extensão SQLAlchemy, create_all e commit com tratamento de erro
├── errors.py               # exceções de domínio (AppError e filhas)
├── seed.py                 # dados iniciais
├── config/
│   ├── settings.py         # configuração lida do ambiente
│   └── constants.py        # status, faixas, limites e papéis
├── models/                 # Task, User, Category: dados, consultas e regras da entidade
├── controllers/            # fluxo dos casos de uso e validação
│   └── validators.py
├── routes/                 # Blueprints: só mapeiam URL para controller
├── middlewares/
│   ├── error_handler.py    # tradução central de erros para JSON
│   └── admin_guard.py      # guarda das operações administrativas
├── services/
│   └── notification_service.py   # integração de e-mail, configurada por injeção
├── utils/
│   ├── clock.py            # utcnow() sem tzinfo
│   └── metrics.py          # taxa de conclusão
├── .env.example
└── requirements.txt
```

Dependência entre camadas: `routes -> controllers -> models -> config/database`.
