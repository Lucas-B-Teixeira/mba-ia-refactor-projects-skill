# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express, refatorada para MVC como parte do desafio `refactor-arch`.

## Como rodar

```bash
npm install
ADMIN_API_KEY=troque-por-uma-chave-forte npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória por padrão e já carrega seeds automaticamente no boot.

Exemplos de requisições estão em `api.http`.

## Variáveis de ambiente

Veja `.env.example`.

| Variável | Padrão | Descrição |
|---|---|---|
| `PORT` | `3000` | Porta HTTP |
| `DB_PATH` | `:memory:` | Caminho do banco SQLite |
| `ADMIN_API_KEY` | vazio | Chave exigida no header `X-Admin-Key` pelas rotas administrativas. Sem ela, essas rotas respondem 403 |

## Endpoints

| Método | Caminho | Observação |
|---|---|---|
| POST | `/api/checkout` | Corpo: `usr`, `eml`, `pwd` (opcional), `c_id`, `card` |
| GET | `/api/admin/financial-report` | Exige `X-Admin-Key` |
| DELETE | `/api/users/:id` | Exige `X-Admin-Key`. Remove também matrículas e pagamentos do usuário |

## Estrutura

```
src/
├── app.js                  # composition root: monta dependências e sobe o servidor
├── errors.js               # erros de domínio (ValidationError, NotFoundError, ForbiddenError)
├── config/                 # variáveis de ambiente e constantes de negócio
├── database/               # conexão SQLite promisificada, transações, schema e seed
├── models/                 # acesso a dados (queries parametrizadas)
├── controllers/            # fluxo e regras (checkout, relatório, usuários)
├── routes/                 # só mapeia URL para controller
├── middlewares/            # erro central, guarda admin, asyncHandler
└── services/               # hash de senha e gateway de pagamento simulado
```
