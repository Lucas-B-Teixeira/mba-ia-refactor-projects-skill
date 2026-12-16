# Skill refactor-arch: refatoração arquitetural automatizada

Desafio do MBA em IA da Full Cycle. A ideia é criar uma skill do Claude Code, a `refactor-arch`, que olha para um projeto backend qualquer, encontra os problemas de arquitetura, mostra um relatório e, depois que eu aprovo, refatora o código para o padrão MVC e confere se a aplicação continua funcionando.

O repositório tem 3 projetos de teste, cada um em uma stack diferente:

| Projeto | Stack | Domínio |
|---|---|---|
| `code-smells-project` | Python + Flask + SQLite | API de e-commerce (produtos, usuários, pedidos) |
| `ecommerce-api-legacy` | Node.js + Express + SQLite | API de cursos com checkout |
| `task-manager-api` | Python + Flask + SQLAlchemy | Gerenciador de tarefas |

A skill está em `.claude/skills/refactor-arch/` dentro de cada projeto (as três cópias são idênticas). Os relatórios da Fase 2 estão em `reports/`. A skill foi rodada de verdade no Claude Code CLI, uma vez em cada projeto, com `claude "/refactor-arch"`. O código refatorado de cada pasta é o que ela produziu na Fase 3.

---

## A) Análise Manual

Antes de escrever a skill eu li o código dos três projetos para saber o que ela precisava achar. Abaixo ficam os problemas que anotei, com arquivo e linha do código original.

### Projeto 1: code-smells-project

| # | Severidade | Problema | Onde | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | SQL Injection: todas as queries concatenam texto da requisição | `models.py` (várias linhas, ex. 28, 47-50, 126-129) | O login com `' OR '1'='1' --` entra sem senha, e qualquer campo permite ler ou apagar o banco |
| 2 | CRITICAL | `SECRET_KEY` escrita no código | `app.py:7` | Quem vê o repositório conhece a chave |
| 3 | CRITICAL | `/admin/query` executa qualquer SQL e `/admin/reset-db` apaga tudo sem proteção | `app.py:47-78` | Qualquer cliente destrói os dados com uma requisição |
| 4 | CRITICAL | Senhas em texto puro, e o health check devolve a secret key | `models.py:105-131`, `controllers.py:285-289` | Vazou o banco, vazaram todas as senhas |
| 5 | HIGH | Regra de negócio e SQL dentro dos controllers, e conexão global | `controllers.py`, `database.py:4-10` | Não dá para testar sem HTTP e todas as threads dividem uma conexão |
| 6 | HIGH | Criar pedido sem transação, cancelar não devolve estoque | `models.py:133-169`, `controllers.py:247-250` | Estoque fica inconsistente |
| 7 | MEDIUM | N+1 na listagem de pedidos | `models.py:171-233` | 1 + N + N*M queries por chamada |
| 8 | MEDIUM | Lógica de serialização duplicada, validação diferente entre criar e atualizar | `models.py:12-40`, `controllers.py:28-90` | Corrigir num lugar esquece o outro |
| 9 | LOW | Números mágicos (faixas de desconto, limites) | `models.py:256-262`, `controllers.py:47-52` | Regra de negócio escondida em literal |
| 10 | LOW | Nomes ruins (`cursor2`, `cursor3`, `id` sobrescrevendo o builtin) | `models.py:187-223` | Leitura difícil |

### Projeto 2: ecommerce-api-legacy

| # | Severidade | Problema | Onde | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | Chave live do gateway de pagamento e senha do banco no código | `utils.js:1-7` | Credencial de produção no repositório |
| 2 | CRITICAL | God Class: `AppManager` cria banco, seed, rotas e regras | `AppManager.js:1-141` | Tudo acoplado em uma classe |
| 3 | CRITICAL | Senha "criptografada" com base64 e número do cartão no log | `utils.js:17-23`, `AppManager.js:45` | Base64 não é hash, e o log expõe o cartão |
| 4 | HIGH | Checkout em várias etapas sem transação, cria usuário mesmo com pagamento negado | `AppManager.js:50-72` | Sobra usuário órfão e dados inconsistentes |
| 5 | HIGH | Callback hell no checkout e no relatório | `AppManager.js:37-77, 83-128` | Fluxo difícil de seguir e de tratar erro |
| 6 | HIGH | Rotas administrativas sem autenticação | `AppManager.js:80, 131` | Qualquer um lê o faturamento ou apaga usuário |
| 7 | MEDIUM | N+1 no relatório financeiro | `AppManager.js:92-106` | Uma query por curso e por matrícula |
| 8 | MEDIUM | Cache global mutável e bloco de montagem duplicado | `utils.js:9-15`, `AppManager.js:95-122` | Estado compartilhado entre requisições |
| 9 | LOW | Magic numbers e nomes como `u`, `e`, `p` | `AppManager.js:29-33, 89-106` | Leitura ruim |
| 10 | LOW | Código morto e `console.log` como logging | `utils.js:2-5, 25`, `AppManager.js:45` | Ruído |

### Projeto 3: task-manager-api

| # | Severidade | Problema | Onde | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | `SECRET_KEY` e credenciais de SMTP no código | `app.py:13`, `services/notification_service.py:7-10` | Segredos no repositório |
| 2 | CRITICAL | Senha com MD5 sem salt, e `password` aparece nas respostas de usuário | `models/user.py:16-32`, `routes/user_routes.py:33, 85-86` | MD5 se quebra em segundos, e a API entrega o hash |
| 3 | CRITICAL | `debug=True` fixo | `app.py:34` | Debugger do Werkzeug exposto |
| 4 | HIGH | Rotas com validação, regra e acesso ao banco misturados | `routes/task_routes.py`, `user_routes.py`, `report_routes.py` | Sem camada de controller |
| 5 | HIGH | Login devolve token falso e nenhuma rota confere identidade | `routes/user_routes.py:207-211` | Qualquer um altera role ou apaga usuário |
| 6 | MEDIUM | N+1 em tasks, usuários e relatórios | `routes/task_routes.py:41-57`, `report_routes.py:55-68` | `/tasks` fazia 17 queries com poucos dados |
| 7 | MEDIUM | `datetime.utcnow()` e `Query.get()` deprecated | 23 usos e 16 usos | Já geram warning, vão quebrar em versões futuras |
| 8 | MEDIUM | Tratamento de erro repetido e validação que gera 500 (ex. prioridade como texto) | `routes/*.py` | Entrada inválida derruba a requisição |
| 9 | LOW | Código morto (service de notificação nunca usado, helpers sem uso, dependências sem uso) | `services/`, `utils/helpers.py` | Peso morto |
| 10 | LOW | Magic numbers e `print` como log | `routes/task_routes.py:96-99, 110` | Leitura ruim |

---

---

## B) Construção da Skill

### Estrutura

```
.claude/skills/refactor-arch/
├── SKILL.md
└── references/
    ├── project-analysis.md       # heurísticas para detectar stack, banco e arquitetura
    ├── anti-patterns-catalog.md  # 20 anti-patterns com severidade e sinais de detecção
    ├── report-template.md        # formato do relatório da Fase 2
    ├── mvc-guidelines.md         # como deve ficar a arquitetura alvo
    └── refactoring-playbook.md   # 16 padrões de transformação com antes e depois
```

### Decisões de design

- **O `SKILL.md` é o roteiro, as referências são o conhecimento.** O arquivo principal diz o que fazer em cada fase e quando parar. O que muda de projeto para projeto (o que é um anti-pattern, como é o MVC alvo, como transformar) fica nos arquivos de referência, que a skill lê só no momento em que precisa.
- **Pausa obrigatória no fim da Fase 2.** A skill imprime o relatório e pergunta `Proceed with refactoring (Phase 3)? [y/n]`. Sem o `y`, nenhum arquivo do projeto é alterado (a única escrita permitida antes disso é o relatório).
- **Linha exata e conferida.** Cada finding cita arquivo e linhas. Antes de imprimir, a skill reabre o código nas linhas citadas e confirma que o trecho está lá. A contagem de arquivos e linhas vem de `wc -l`, não de estimativa. Ocorrências do mesmo anti-pattern ficam num finding só, com todas as linhas.
- **Baseline antes de mexer.** Na Fase 3, antes de refatorar, a skill sobe a aplicação original e grava a resposta de cada endpoint. Depois da refatoração ela sobe de novo e compara. Mudança de comportamento só é aceita se for correção de segurança ou de bug, e precisa ser listada no resumo.
- **Validação repetida depois de qualquer edição.** Se a skill mexe no código depois da comparação completa, ela precisa repetir a comparação inteira.
- **Resumo final honesto.** A linha "Zero anti-patterns remaining" só aparece com ✓ quando "Not Fixed" está vazio. Senão aparece ✗ com a lista de IDs que sobraram.
- **Limpeza do servidor.** No Windows, matar só o processo que escuta a porta pode deixar o launcher do Python vivo, com o servidor antigo ainda respondendo. A skill manda matar o processo e o pai e confirmar que a porta ficou livre antes de validar.

### Catálogo de anti-patterns

São 20, divididos assim:

| Severidade | Anti-patterns |
|---|---|
| CRITICAL | AP-01 credenciais no código, AP-02 SQL Injection, AP-03 God Class, AP-04 senha insegura, AP-05 endpoints perigosos e dados sensíveis expostos |
| HIGH | AP-06 regra de negócio no controller, AP-07 estado global, AP-08 acoplamento sem injeção de dependência, AP-09 sem transação ou sem integridade, AP-10 sem autenticação, AP-11 callback hell |
| MEDIUM | AP-12 N+1, AP-13 duplicação, AP-14 validação ausente e erros engolidos, AP-15 APIs deprecated, AP-16 tratamento de erro repetido |
| LOW | AP-17 magic numbers, AP-18 nomes ruins, AP-19 código morto, AP-20 logging improvisado |

Escolhi esses porque são os que apareceram na minha leitura manual dos três projetos (seção A) e porque cobrem as quatro faixas de severidade do enunciado. O AP-15 tem uma tabela de APIs deprecated por ecossistema (Python, Flask, SQLAlchemy, Node, Express). Só entra ali o que tem aviso oficial de deprecação (`datetime.utcnow()`, `Query.get()`, `new Buffer()` e parecidos). Prática ruim, como `debug=True` ou callbacks aninhados, tem seu próprio anti-pattern e não conta como API deprecated.

### Como ela é agnóstica de tecnologia

O catálogo descreve o problema pelo sintoma (por exemplo "query montada com concatenação de texto vinda da requisição") e dá exemplos do sintoma em Python e em JavaScript, em vez de depender de uma biblioteca. A Fase 1 detecta linguagem, framework e banco olhando manifestos (`requirements.txt`, `package.json`, `pom.xml`, `go.mod`, `composer.json`) e imports. A arquitetura alvo é descrita em papéis (config, model, controller, rota, middleware, entry point), e cada stack mapeia os papéis para seus próprios arquivos. Eu só testei em Python/Flask e Node/Express, então para outras linguagens a skill depende de a descrição por papéis ser suficiente.

### Iterações e desafios

Como o enunciado sugere, não acertei de primeira. Rodei a skill seis vezes nos três projetos, e a cada rodada li os relatórios e os resumos da Fase 3 procurando erro. O que encontrei e corrigi nas referências:

- **Linhas.** Escrevi um script que confere cada `arquivo:linha` do relatório contra o código original (no git). Numa rodada apareceu um finding com `File: ver seção Deprecated APIs`, sem linha. A regra passou a proibir isso, inclusive para APIs deprecated. Na rodada final, as 389 referências de linha dos três relatórios apontam para linhas existentes e com código.
- **Falso positivo de API deprecated.** A skill listava `debug=True` e o `sqlite3` com callbacks como "API deprecated". Não são. O catálogo agora separa prática ruim de API deprecated.
- **Falso positivo de integridade.** No projeto 3 ela apontou categoria apagada deixando tasks órfãs, mas o ORM já zera o `category_id`. Agora ela precisa ler os relacionamentos do ORM antes de registrar esse tipo de finding.
- **Resumo que se contradizia.** Num resumo, a linha "Zero anti-patterns remaining" vinha com ✓ logo acima de uma lista de itens "Not Fixed". Agora é regra: ✓ só com "Not Fixed" vazio.
- **Validação velha.** Num caso a skill renomeou um parâmetro depois da comparação completa e fez só um teste rápido. Agora ela repete tudo.
- **Documentação desatualizada.** Num caso o header admin mudou e o `api.http` ficou com o antigo. A skill passou a atualizar README e arquivos de exemplo.
- **Escalada de privilégio.** No projeto 3 qualquer um conseguia virar admin com um `PUT /users/<id>`. O playbook agora trata alterar `role`, criar admin e apagar usuário como operações protegidas pela chave de admin.
- **Windows.** O servidor antigo continuar respondendo depois de "parado" quase invalidou uma validação. A skill agora confirma que a porta está livre.

---

## C) Resultados

Tudo abaixo vem da última rodada, com a skill final. Em cada projeto rodei `claude "/refactor-arch"` (sem argumentos, como no enunciado). A skill fez as Fases 1 e 2, salvou o relatório em `reports/` e parou na pergunta `[y/n]`. Respondi `y` na mesma sessão e ela seguiu com a Fase 3. Usei o modo não interativo (`claude -p`), então o `y` foi uma segunda chamada retomando a sessão. A skill salva o relatório como `audit-<nome-da-pasta>.md`, e eu renomeei para `audit-project-1.md`, `-2.md` e `-3.md`.

### Achados por severidade

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Total | APIs deprecated |
|---|---|---|---|---|---|---|
| code-smells-project | 6 | 5 | 4 | 4 | 19 | nenhuma (seção do relatório lista o que foi verificado) |
| ecommerce-api-legacy | 5 | 6 | 3 | 4 | 18 | nenhuma |
| task-manager-api | 4 | 3 | 6 | 4 | 17 | `datetime.utcnow()` e `Model.query.get()` |

Relatórios completos: [reports/audit-project-1.md](reports/audit-project-1.md), [reports/audit-project-2.md](reports/audit-project-2.md), [reports/audit-project-3.md](reports/audit-project-3.md).

Dos problemas da minha análise manual (seção A), a Fase 2 encontrou todos os anti-patterns de cada projeto, menos a duplicação de lógica no projeto 2. Isso dá 10 de 10 no projeto 1, 12 de 13 no projeto 2 e 12 de 12 no projeto 3, bem acima do mínimo de 5.

### Estrutura antes e depois

**code-smells-project** (4 arquivos Python, ~780 linhas, para 26 arquivos e ~1000 linhas)

```
Antes                       Depois
app.py                      app.py               (create_app, composition root)
controllers.py              errors.py
models.py                   database.py          (conexão por requisição)
database.py                 config/              (settings, constants)
                            models/              (produto, usuario, pedido)
                            controllers/         (produto, usuario, pedido, relatorio, sistema, validators)
                            routes/              (Blueprints finos por recurso)
                            middlewares/         (error_handler, admin_guard)
                            services/            (notification_service)
```

**ecommerce-api-legacy** (3 arquivos JS, ~180 linhas, para 20 arquivos e ~470 linhas)

```
Antes                       Depois
src/app.js                  src/app.js           (createApp, composition root)
src/AppManager.js           src/errors.js
src/utils.js                src/config/          (index, constants)
                            src/database/        (connection com promises, schema)
                            src/models/          (user, course, enrollment, payment, auditLog)
                            src/controllers/     (checkout, report, user)
                            src/routes/index.js
                            src/middlewares/     (errorHandler, adminGuard, asyncHandler)
                            src/services/        (passwordService, paymentService)
```

**task-manager-api** (15 arquivos Python, ~1160 linhas, para 32 arquivos e ~1350 linhas)

```
Antes                       Depois
app.py                      app.py               (create_app, composition root)
database.py                 database.py
seed.py                     errors.py
models/ (3)                 config/              (settings, constants)
routes/ (3)                 models/              (task, user, category)
services/ (1)               controllers/         (task, user, category, report, health, validators)
utils/helpers.py            routes/              (task, user, category, report, health)
                            middlewares/         (error_handler, admin_guard)
                            services/            (notification_service)
                            utils/               (clock, metrics)
```

### Checklist de validação

| Item | P1 | P2 | P3 |
|---|---|---|---|
| **Fase 1** | | | |
| Linguagem detectada corretamente | [x] | [x] | [x] |
| Framework detectado corretamente | [x] | [x] | [x] |
| Domínio da aplicação descrito corretamente | [x] | [x] | [x] |
| Número de arquivos analisados condiz com a realidade | [x] | [x] | [x] |
| **Fase 2** | | | |
| Relatório segue o template definido nos arquivos de referência | [x] | [x] | [x] |
| Cada finding tem arquivo e linhas exatos | [x] | [x] | [x] |
| Findings ordenados por severidade (CRITICAL → LOW) | [x] | [x] | [x] |
| Mínimo de 5 findings identificados | [x] | [x] | [x] |
| Detecção de APIs deprecated incluída (se aplicável) | [x] | [x] | [x] |
| Skill pausa e pede confirmação antes da Fase 3 | [x] | [x] | [x] |
| **Fase 3** | | | |
| Estrutura de diretórios segue padrão MVC | [x] | [x] | [x] |
| Configuração extraída para módulo de config (sem hardcoded) | [x] | [x] | [x] |
| Models criados para abstrair dados | [x] | [x] | [x] |
| Views/Routes separadas para visualização ou roteamento | [x] | [x] | [x] |
| Controllers concentram o fluxo da aplicação | [x] | [x] | [x] |
| Error handling centralizado | [x] | [x] | [x] |
| Entry point claro | [x] | [x] | [x] |
| Aplicação inicia sem erros | [x] | [x] | [x] |
| Endpoints originais respondem corretamente | [x] | [x] | [x] |

Como cada item foi conferido:

- **Fase 1:** comparei o bloco impresso com o que o projeto tem de fato (stack, domínio, tabelas, número de endpoints).
- **Fase 2, linhas exatas:** o script de verificação comparou cada `arquivo:linha` dos três relatórios com o código original. Resultado: 144 referências no projeto 1, 54 no projeto 2 e 191 no projeto 3, todas válidas (existem e têm código), nenhuma ignorada.
- **Fase 2, pausa:** nas três execuções a primeira chamada terminou na pergunta `[y/n]` e a refatoração só começou depois do meu `y`.
- **Fase 3:** a comparação com o baseline foi feita pela própria skill, e depois eu subi os três apps por conta própria (logs abaixo).

### Comparação com o baseline (feita pela skill)

| Projeto | Endpoints | Chamadas comparadas | Idênticas | Diferentes (só mudanças listadas) | Anti-patterns que sobraram |
|---|---|---|---|---|---|
| code-smells-project | 18/18 | 79 | 63 | 16 | AP-09, AP-10, AP-17 |
| ecommerce-api-legacy | 3/3 | 13 | 9 | 4 | nenhum |
| task-manager-api | 22/22 | 108 | 93 | 15 | AP-04, AP-10, AP-19, AP-20 |

### Aplicações rodando depois da refatoração

Subi cada projeto refatorado a partir de uma cópia temporária e chamei os endpoints. Nenhum log de boot tem aviso de deprecação (testei com `python -W always`).

**code-smells-project (Python/Flask)**

```
 * Serving Flask app 'app'
 * Debug mode: off
 * Running on http://127.0.0.1:5000
2026-12-16 10:23:04,662 INFO controllers.produto_controller: Listando 10 produtos
2026-12-16 10:23:04,880 INFO controllers.usuario_controller: Login bem-sucedido para o usuario 1
2026-12-16 10:23:04,897 INFO controllers.usuario_controller: Login falhou
(linhas com 'deprecat' no log: 0)

GET    /health                                -> 200  {"counts":{"pedidos":0,"produtos":10,"usuarios":3},"databa
GET    /produtos                              -> 200  {"dados":[{"ativo":1,"categoria":"informatica","criado_em"
GET    /produtos/1                            -> 200  {"dados":{"ativo":1,"categoria":"informatica","criado_em":
GET    /produtos/busca?q=note                 -> 200  {"dados":[{"ativo":1,"categoria":"informatica","criado_em"
GET    /usuarios                              -> 200  {"dados":[{"criado_em":"2026-12-16 13:23:04","email":"admi
POST   /login                                 -> 200  {"dados":{"email":"admin@loja.com","id":1,"nome":"Admin","
POST   /login                                 -> 401  {"erro":"Email ou senha inv\u00e1lidos","sucesso":false}
POST   /pedidos                               -> 201  {"dados":{"pedido_id":1,"total":5999.99},"mensagem":"Pedid
GET    /pedidos                               -> 200  {"dados":[{"criado_em":"2026-12-16 13:23:04","id":1,"itens
GET    /relatorios/vendas                     -> 200  {"dados":{"desconto_aplicavel":300.0,"faturamento_bruto":5
POST   /admin/query                           -> 403  {"erro":"Acesso administrativo desabilitado ou chave inv\u
POST   /admin/reset-db                        -> 403  {"erro":"Acesso administrativo desabilitado ou chave inv\u
```

**ecommerce-api-legacy (Node/Express)**

```
Frankenstein LMS rodando na porta 3000...
(linhas com 'deprecat' no log: 0)

POST   /api/checkout                          -> 200  {"msg":"Sucesso","enrollment_id":2}
POST   /api/checkout                          -> 400  Pagamento recusado
GET    /api/admin/financial-report            -> 403  Acesso administrativo desabilitado ou chave inválida
GET    /api/admin/financial-report            -> 200  [{"course":"Clean Architecture","revenue":1994,"students":
DELETE /api/users/1                           -> 403  Acesso administrativo desabilitado ou chave inválida
DELETE /api/users/1                           -> 200  Usuário deletado com sucesso.
```

**task-manager-api (Python/Flask)**

```
 * Serving Flask app 'app'
 * Debug mode: off
 * Running on http://127.0.0.1:5000
2026-12-16 10:23:19,302 INFO controllers.task_controller: Task criada: 11 - Escrever README
(linhas com 'deprecat' no log: 0)

GET    /                                      -> 200  {"message":"Task Manager API","version":"1.0"}
GET    /health                                -> 200  {"status":"ok","timestamp":"2026-12-16 10:23:18.922442"}
GET    /tasks                                 -> 200  [{"category_id":1,"category_name":"Backend","created_at":"
GET    /tasks/1                               -> 200  {"category_id":1,"created_at":"2026-12-16 13:23:17.187420"
GET    /tasks/search?q=a                      -> 200  [{"category_id":1,"created_at":"2026-12-16 13:23:17.187420
GET    /tasks/stats                           -> 200  {"cancelled":1,"completion_rate":10.0,"done":1,"in_progres
GET    /users                                 -> 200  [{"active":true,"created_at":"2026-12-16 13:23:17.164351",
GET    /categories                            -> 200  [{"color":"#3498db","created_at":"2026-12-16 13:23:17.1738
GET    /reports/summary                       -> 200  {"generated_at":"2026-12-16 13:23:19.082441","overdue":{"c
GET    /reports/user/1                        -> 200  {"statistics":{"cancelled":0,"completion_rate":0.0,"done":
POST   /login                                 -> 200  {"message":"Login realizado com sucesso","token":"fake-jwt
POST   /tasks                                 -> 201  {"category_id":null,"created_at":"2026-12-16 13:23:19.2872
POST   /tasks                                 -> 400  {"error":"T\u00edtulo muito curto"}
PUT    /users/2                               -> 403  {"error":"Acesso administrativo desabilitado ou chave inv\
```

### Mudanças de comportamento (como a skill listou)

**code-smells-project**
- `GET /usuarios` e `GET /usuarios/<id>` não devolvem mais `senha`, e `GET /health` perdeu `secret_key`, `db_path`, `debug` e `ambiente`.
- `POST /admin/query` não executa mais SQL (403). `POST /admin/reset-db` e `GET /relatorios/vendas` exigem `X-Admin-Key` igual a `ADMIN_API_KEY`.
- Login com `' OR '1'='1` agora dá 401. Senhas passam a ser guardadas com hash (as do seed continuam as mesmas).
- Erro inesperado devolve mensagem genérica, sem o texto da exceção.
- Entradas que davam 500 (corpo não JSON no login, `preco_min` não numérico, item sem `produto_id`) agora dão 400. Quantidade menor ou igual a zero é rejeitada, produto repetido não deixa o estoque negativo, e status de pedido inexistente dá 404.
- Host padrão `127.0.0.1` e debug desligado.

**ecommerce-api-legacy**
- `GET /api/admin/financial-report` e `DELETE /api/users/:id` exigem `X-Admin-Key` (403 sem a chave ou sem `ADMIN_API_KEY` configurada).
- O delete remove também matrículas e pagamentos, e usuário inexistente dá 404.
- Checkout com pagamento recusado não cria mais o usuário, e sem `pwd` gera senha aleatória em vez de `123456`.
- `card` que não é texto dá 400 em vez de derrubar a requisição, e falhas internas dão 500 "Erro interno".
- A ordem do relatório passa a ser por id (antes dependia da ordem em que os callbacks terminavam).

**task-manager-api**
- `password` não aparece mais nas respostas de usuário e de login. Hashes novos usam werkzeug, e contas com MD5 continuam entrando e são migradas no primeiro login.
- `DELETE /users/<id>`, `POST /users` com `role` diferente de `user` e `PUT /users/<id>` com `role` ou `active` exigem `X-Admin-Key` (403 sem ela).
- Prioridade ou outros campos com tipo inválido dão 400 em vez de 500.
- Host padrão `127.0.0.1` e debug desligado.

### O que sobrou (listado pela própria skill em "Not Fixed")

- **Autenticação real (AP-10)** nos projetos 1 e 3: não existe login com token. A skill só protegeu as operações administrativas e deixou o ponto de extensão (middleware) pronto. No projeto 3 o login ainda devolve `fake-jwt-token-<id>`.
- **Projeto 1, AP-09:** apagar produto deixa itens de pedido apontando para ele, e o schema não tem chave estrangeira. Resolver mudaria o contrato.
- **Projeto 3:** a verificação de hash MD5 continua só para migrar contas antigas, o `NotificationService` está montado mas nenhum fluxo o chama (ligar mandaria e-mails reais), e o `seed.py` ainda usa `print`.

### Observações entre stacks

- Os mesmos problemas aparecem nas duas linguagens com outra cara. A SQL Injection do Python é concatenação com f-string, e no Node o equivalente é template string, mas o sintoma é o mesmo.
- O callback hell só existiu no Node. A skill resolveu com um wrapper de promises em volta do `sqlite3` e `async/await`, e o relatório virou uma query com JOIN no lugar de uma query por curso e por matrícula.
- No Flask a conexão por requisição vai no `g`. No Express as dependências são montadas no `app.js`.
- Nos projetos Python a validação de entrada virou um módulo `validators` compartilhado, e no Node ficou nos controllers com o `errorHandler` central.
- A skill respeitou o que já existia. No projeto 3, que tinha `models/` e `routes/`, ela manteve esses nomes e acrescentou `controllers/`, `config/` e `middlewares/`, e tirou as rotas de categoria do arquivo de relatórios.
- Só o projeto 3 tinha APIs realmente deprecated. Nos outros dois a skill disse "None found" e listou o que checou.

---

## D) Como Executar

### Pré-requisitos

- Python 3.10 ou mais novo (projetos 1 e 3)
- Node.js 18 ou mais novo (projeto 2)
- Claude Code instalado e logado: `npm install -g @anthropic-ai/claude-code`, depois rodar `claude` uma vez para entrar

### Rodar a skill em cada projeto

Para repetir o experimento, volte a pasta do projeto ao estado original (`git checkout -- <pasta>` e `git clean -fd -e .claude <pasta>`) e rode, dentro dela:

```bash
cd code-smells-project
claude "/refactor-arch"
```

```bash
cd ecommerce-api-legacy
claude "/refactor-arch"
```

```bash
cd task-manager-api
claude "/refactor-arch"
```

A skill imprime a Fase 1, depois o relatório da Fase 2, salva o arquivo em `reports/` (na raiz do repositório, com o nome `audit-<pasta>.md`) e para na pergunta `[y/n]`. Responda `y` para seguir para a refatoração ou `n` para parar sem alterar nada. Se quiser um nome específico, passe como argumento: `claude "/refactor-arch audit-project-1.md"`.

Eu rodei no modo não interativo, em duas chamadas: `claude -p "/refactor-arch" --allowedTools "Read Grep Glob Write Edit Bash"` e depois `claude -p "y" --resume <id da sessão>` com as mesmas permissões.

### Rodar os projetos refatorados

**code-smells-project** (porta 5000)

```bash
cd code-smells-project
pip install -r requirements.txt
python app.py
```

O banco `loja.db` é criado no primeiro boot, com dados de exemplo. Para `/admin/reset-db` use `ADMIN_ENABLED=true`, `ADMIN_API_KEY=algum-valor` e o header `X-Admin-Key`. `GET /relatorios/vendas` também exige o header.

**ecommerce-api-legacy** (porta 3000)

```bash
cd ecommerce-api-legacy
npm install
ADMIN_API_KEY=algum-valor npm start
```

No PowerShell: `$env:ADMIN_API_KEY="algum-valor"; npm start`. As rotas `GET /api/admin/financial-report` e `DELETE /api/users/:id` pedem o header `X-Admin-Key`. O arquivo `api.http` tem exemplos.

**task-manager-api** (porta 5000)

```bash
cd task-manager-api
pip install -r requirements.txt
python seed.py
python app.py
```

Rode o `seed.py` antes do primeiro boot, senão as listagens vêm vazias. As operações administrativas (apagar usuário, mudar `role` ou `active`) exigem `X-Admin-Key` com o valor de `ADMIN_API_KEY`.

### Como validar que a refatoração funcionou

1. Suba o app e chame as rotas principais (`GET /health` nos projetos Flask, `POST /api/checkout` no projeto 2). Os exemplos da seção C mostram o resultado esperado.
2. Confira que o boot não imprime erro nem aviso de deprecação (`python -W always app.py` nos projetos Python).
3. Confira os relatórios: `reports/audit-project-N.md` precisa ter pelo menos 5 findings, ao menos um CRITICAL ou HIGH, e cada `File:` com linhas. Para comparar com o código original, use `git show HEAD:<pasta>/<arquivo>`.
4. Para comparar o comportamento com o original, pegue o commit inicial do repositório, grave as respostas de cada endpoint e compare com as do código refatorado. Esperado: só as diferenças listadas na seção C.

### Ordem sugerida

1. Ler a análise manual (seção A) e o `SKILL.md`.
2. Rodar a skill no `code-smells-project`, o monolito, e olhar o relatório.
3. Repetir no `ecommerce-api-legacy` para ver a mesma skill em outra linguagem.
4. Terminar no `task-manager-api`, que já tinha camadas e é o que tem APIs deprecated.
5. Comparar os relatórios gerados com os de `reports/`.
