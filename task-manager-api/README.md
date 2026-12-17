# task-manager-api

API de Task Manager em Python/Flask (tasks, usuários, categorias e relatórios), organizada em MVC.

## Estrutura

```
app.py                  # entry point: create_app() monta tudo (composition root) e sobe o servidor
config/
  settings.py           # configuração lida de variáveis de ambiente (.env)
  constants.py          # status, faixas, limites e papéis
errors.py               # exceções de domínio (ValidationError, NotFoundError, ...)
database.py             # instância do SQLAlchemy e commit com rollback
models/                 # Task, User, Category: dados, consultas e regras da entidade
controllers/            # fluxo dos casos de uso, validação (validators.py)
routes/                 # só mapeia URL -> controller (um blueprint por recurso)
middlewares/            # auth.py (require_auth / require_admin), error_handler.py
services/               # token_service, notification_service (e-mail), permissions
utils/                  # dates.py (utcnow), calculations.py
seed.py                 # dados de exemplo
```

Dependência entre camadas: routes -> controllers -> models -> config/db.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env            # ajuste os valores
SEED_PASSWORD=<senha> python seed.py   # popula o banco (senha dos 3 usuários de exemplo)
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (host, porta e debug vêm do `.env`).
O banco SQLite fica em `instance/tasks.db`. **Rode o seed antes do primeiro boot**, senão os endpoints retornam listas vazias.

### Variáveis de ambiente

| Variável | Para que serve | Padrão |
|---|---|---|
| `SECRET_KEY` | assina os tokens de login (se vazia, gera uma chave aleatória a cada boot) | aleatória |
| `TOKEN_TTL_SECONDS` | validade do token | 3600 |
| `DATABASE_URL` | URL do banco | `sqlite:///tasks.db` |
| `HOST` / `PORT` / `DEBUG` / `LOG_LEVEL` | servidor | `127.0.0.1` / `5000` / `false` / `INFO` |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` | e-mail de task atribuída (opcional) | vazio: só registra no log |
| `SEED_PASSWORD` | usado só pelo `seed.py` | obrigatório no seed |

## Autenticação

1. `POST /login` com `{"email": "...", "password": "..."}` devolve `{"message", "user", "token"}`.
2. Envie o token nas demais rotas: `Authorization: Bearer <token>`.

```bash
TOKEN=$(curl -s -X POST localhost:5000/login -H 'Content-Type: application/json' \
  -d '{"email":"joao@email.com","password":"<SEED_PASSWORD>"}' | python -c "import sys,json;print(json.load(sys.stdin)['token'])")
curl -H "Authorization: Bearer $TOKEN" localhost:5000/tasks
```

Sem token (ou token inválido/expirado) as rotas protegidas respondem `401`; sem permissão, `403`.

| Acesso | Rotas |
|---|---|
| Públicas | `GET /`, `GET /health`, `POST /login`, `POST /users` (cadastro com papel `user`) |
| Login | `/tasks*` (excluir task: dono ou admin), `GET /categories`, dados do próprio usuário (`GET/PUT /users/<id>`, `GET /users/<id>/tasks`, `GET /reports/user/<id>`) |
| Admin | `GET /users`, `DELETE /users/<id>`, criar/editar/remover categorias, `GET /reports/summary`, criar usuário com papel diferente de `user`, alterar `role`/`active` |

## Endpoints

`GET /`, `GET /health`, `POST /login`
`GET|POST /tasks`, `GET|PUT|DELETE /tasks/<id>`, `GET /tasks/search`, `GET /tasks/stats`
`GET|POST /users`, `GET|PUT|DELETE /users/<id>`, `GET /users/<id>/tasks`
`GET|POST /categories`, `PUT|DELETE /categories/<id>`
`GET /reports/summary`, `GET /reports/user/<id>`

Erros seguem o formato `{"error": "mensagem"}`.
