# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express, refatorada para MVC pelo desafio `refactor-arch`.

## Como rodar

```bash
npm install
cp .env.example .env   # ajuste os valores e exporte as variáveis no ambiente
npm start
```

A aplicação sobe em `http://localhost:3000` (variável `PORT`). O banco SQLite é em memória por padrão (`DB_PATH`) e carrega seeds no boot. As variáveis de ambiente estão em `.env.example`; o Node não carrega `.env` sozinho, então exporte as variáveis (ou use `node --env-file=.env src/app.js`).

## Estrutura

```
src/
├── app.js              # composition root: monta dependências e sobe o servidor
├── config/             # variáveis de ambiente e constantes de negócio
├── database/           # conexão promisificada, transações, schema e seed
├── models/             # acesso a dados (queries parametrizadas)
├── controllers/        # fluxo e regras de negócio
├── routes/             # mapeamento URL -> controller
├── middlewares/        # autenticação, tratamento de erro central
├── services/           # senha (scrypt), token assinado, gateway de pagamento
└── utils/              # logger e validadores
```

## Endpoints

| Método | Rota | Acesso |
|---|---|---|
| POST | `/api/auth/login` | público (`email`, `password`; devolve `{ token }`) |
| POST | `/api/checkout` | público |
| GET | `/api/admin/financial-report` | admin (`Authorization: Bearer <token>`) |
| DELETE | `/api/users/:id` | admin (`Authorization: Bearer <token>`) |

O admin é criado no boot com `ADMIN_EMAIL` e `ADMIN_PASSWORD`. Sem essas variáveis, as rotas de admin ficam inacessíveis.

Exemplos de requisições estão em `api.http`.
