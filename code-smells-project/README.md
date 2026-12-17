# code-smells-project

API de E-commerce em Python/Flask (produtos, usuários, pedidos e relatório de vendas), organizada em MVC.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo.

## Configuração (variáveis de ambiente)

Veja `.env.example`. Principais variáveis:

| Variável | Padrão | Uso |
|---|---|---|
| `SECRET_KEY` | aleatória a cada boot | assina os tokens de login |
| `DEBUG` | `false` | modo debug do Flask |
| `HOST` / `PORT` | `127.0.0.1` / `5000` | endereço do servidor |
| `DB_PATH` | `loja.db` | arquivo SQLite |
| `TOKEN_TTL_SECONDS` | `3600` | validade do token |
| `ADMIN_ENABLED` | `false` | habilita `POST /admin/reset-db` |

## Estrutura

```
app.py                 # composition root (create_app) e boot do servidor
config/                # settings.py (ambiente) e constants.py (regras de negócio)
errors.py              # exceções de domínio
database.py            # conexão por requisição, transação e schema
seed.py                # dados de exemplo
models/                # acesso a dados (queries parametrizadas), um por entidade
controllers/           # fluxo, validação e regras de negócio
views/                 # Blueprints: só mapeiam URL para controller
middlewares/           # auth.py (token e papéis) e error_handler.py
services/              # token_service e notification_service
```

Dependência: `views -> controllers -> models -> database/config`.

## Autenticação

1. `POST /login` com `{"email", "senha"}` devolve o usuário e um `token` em `dados.token`.
2. Envie `Authorization: Bearer <token>` nas rotas protegidas.

```bash
curl -s -X POST http://127.0.0.1:5000/login -H "Content-Type: application/json" \
  -d '{"email": "admin@loja.com", "senha": "admin123"}'
curl -s http://127.0.0.1:5000/usuarios -H "Authorization: Bearer <token>"
```

Usuários de exemplo (seed): `admin@loja.com` / `admin123` (admin), `joao@email.com` / `123456` e `maria@email.com` / `senha123` (clientes).

| Acesso | Rotas |
|---|---|
| Públicas | `GET /`, `GET /health`, `POST /login`, `POST /usuarios`, `GET /produtos`, `GET /produtos/busca`, `GET /produtos/<id>` |
| Logado | `POST /pedidos` (cliente só para si mesmo) |
| Próprio usuário ou admin | `GET /usuarios/<id>`, `GET /pedidos/usuario/<id>` |
| Admin | `GET /usuarios`, `POST/PUT/DELETE /produtos`, `GET /pedidos`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`, `POST /admin/reset-db` (exige `ADMIN_ENABLED=true`), `POST /admin/query` (removida, responde 410) |

Sem token a resposta é 401; com token sem permissão, 403.
