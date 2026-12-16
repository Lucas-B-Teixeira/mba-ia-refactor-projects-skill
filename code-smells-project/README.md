# code-smells-project

API de E-commerce em Python/Flask (produtos, usuários, pedidos e relatório de vendas), refatorada para MVC.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000`. O banco SQLite (`loja.db`) é criado no primeiro boot, com produtos e usuários de exemplo (senhas gravadas com hash).

## Configuração (variáveis de ambiente)

Veja `.env.example`.

| Variável | Padrão | Uso |
|---|---|---|
| `SECRET_KEY` | aleatória a cada boot | Chave do Flask |
| `DEBUG` | `false` | Modo debug |
| `HOST` / `PORT` | `127.0.0.1` / `5000` | Endereço do servidor |
| `DB_PATH` | `loja.db` | Arquivo SQLite |
| `ADMIN_API_KEY` | vazia (desabilitado) | Chave do header `X-Admin-Key` |

Rotas `/admin/reset-db`, `/admin/query` e `/relatorios/vendas` exigem o header `X-Admin-Key: <ADMIN_API_KEY>`. Sem a variável definida elas respondem 403. `/admin/query` não executa mais SQL arbitrário e sempre responde 403.

## Estrutura

```
app.py               # create_app(): composition root e entry point
config/              # settings.py (ambiente) e constants.py (regras de negócio)
errors.py            # exceções de domínio (AppError e filhas)
database.py          # conexão por requisição, schema, seed
models/              # acesso a dados (queries parametrizadas, transações)
controllers/         # fluxo, validação e regras de negócio
routes/              # Blueprints: só mapeiam URL para controller
middlewares/         # error_handler.py e admin_guard.py
services/            # notification_service.py
```

Dependência: routes -> controllers -> models -> database/config.

## Endpoints

`GET /`, `GET /health`, `GET|POST /produtos`, `GET /produtos/busca`, `GET|PUT|DELETE /produtos/<id>`, `GET|POST /usuarios`, `GET /usuarios/<id>`, `POST /login`, `GET|POST /pedidos`, `GET /pedidos/usuario/<id>`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`, `POST /admin/reset-db`, `POST /admin/query`.
