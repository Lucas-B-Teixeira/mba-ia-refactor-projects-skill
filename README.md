# Skill refactor-arch: refatoração arquitetural automatizada

Desafio do MBA em IA da Full Cycle. A ideia é criar uma skill do Claude Code, a `refactor-arch`, que olha para um projeto backend qualquer, encontra os problemas de arquitetura, mostra um relatório e, depois que eu aprovo, refatora o código para o padrão MVC e confere se a aplicação continua funcionando.

O repositório tem 3 projetos de teste, cada um em uma stack diferente:

| Projeto | Stack | Domínio |
|---|---|---|
| `code-smells-project` | Python + Flask + SQLite | API de e-commerce (produtos, usuários, pedidos) |
| `ecommerce-api-legacy` | Node.js + Express + SQLite | API de cursos com checkout |
| `task-manager-api` | Python + Flask + SQLAlchemy | Gerenciador de tarefas |

A skill está em `.claude/skills/refactor-arch/` dentro de cada projeto (as três cópias são idênticas). Os relatórios da Fase 2 estão em `reports/`. A skill foi rodada de verdade no Claude Code CLI, no modo interativo, uma vez em cada projeto, com `claude "/refactor-arch"`. O código refatorado de cada pasta é o que ela produziu na Fase 3.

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
- **Corrigir tudo, sem deixar sobra.** A skill não pode largar finding pela metade. Só vai para "Not Fixed" o que for impossível de corrigir, com o motivo. Scripts auxiliares (como o `seed.py`) passam pelas mesmas regras, e código novo sem uso é ligado ao fluxo ou apagado.
- **Autenticação de verdade.** Quando existe o AP-10, o playbook manda implementar token assinado com expiração, um middleware de login e outro de papel admin, e uma política clara de rotas públicas, logadas e de admin. Se o projeto não tem login, a skill cria um mínimo. Usa só o que a stack já tem: `itsdangerous` no Flask e `crypto` no Node, sem dependência nova.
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

Como o enunciado sugere, não acertei de primeira. Rodei a skill sete vezes nos três projetos, e a cada rodada li os relatórios e os resumos da Fase 3 procurando erro. O que encontrei e corrigi nas referências:

- **Linhas.** Escrevi um script que confere cada `arquivo:linha` do relatório contra o código original (no git). Numa rodada apareceu um finding com `File: ver seção Deprecated APIs`, sem linha. A regra passou a proibir isso, inclusive para APIs deprecated. Na rodada final, as 477 referências de linha dos três relatórios apontam para linhas existentes e com código.
- **Falso positivo de API deprecated.** A skill listava `debug=True` e o `sqlite3` com callbacks como "API deprecated". Não são. O catálogo agora separa prática ruim de API deprecated.
- **Falso positivo de integridade.** No projeto 3 ela apontou categoria apagada deixando tasks órfãs, mas o ORM já zera o `category_id`. Agora ela precisa ler os relacionamentos do ORM antes de registrar esse tipo de finding.
- **Resumo que se contradizia.** Num resumo, a linha "Zero anti-patterns remaining" vinha com ✓ logo acima de uma lista de itens "Not Fixed". Agora é regra: ✓ só com "Not Fixed" vazio.
- **Validação velha.** Num caso a skill renomeou um parâmetro depois da comparação completa e fez só um teste rápido. Agora ela repete tudo.
- **Documentação desatualizada.** Num caso o header admin mudou e o `api.http` ficou com o antigo. A skill passou a atualizar README e arquivos de exemplo.
- **Escalada de privilégio.** No projeto 3 qualquer um conseguia virar admin com um `PUT /users/<id>`. O playbook passou a tratar alterar `role`, criar admin e apagar usuário como operações só de admin.
- **Skill incompleta.** Numa rodada a skill deixou sobras: login ainda com token falso, MD5, `print` no `seed.py` e um service sem uso. Eu tinha escrito no playbook para não inventar login, e isso deixava o AP-10 sem solução. Mudei: agora ela implementa autenticação real, refatora os scripts auxiliares e só fecha com zero pendências. Rodei tudo de novo e os três projetos terminaram com "Zero anti-patterns remaining".
- **Rodar de verdade, no modo interativo.** Eu tinha rodado com `claude -p`. Na rodada final usei o terminal interativo, como no enunciado. As telas de primeira configuração e de confiar na pasta aparecem, e o `[y/n]` da Fase 2 foi respondido na própria tela.
- **Windows.** O servidor antigo continuar respondendo depois de "parado" quase invalidou uma validação. A skill agora confirma que a porta está livre.

---

## C) Resultados

Tudo abaixo vem da rodada final, com a skill completa. Em cada projeto rodei `claude "/refactor-arch"` (sem argumentos, como no enunciado) no terminal interativo do Claude Code, a partir de uma cópia limpa do código original. A skill fez as Fases 1 e 2, salvou o relatório em `reports/` e parou na pergunta `[y/n]`, sem alterar nenhum arquivo do projeto. Respondi `y` na própria tela e ela seguiu com a Fase 3. O terminal foi controlado por um script (pseudo-terminal) que abriu o `claude`, esperou a pergunta e digitou o `y`. A skill salva o relatório como `audit-<nome-da-pasta>.md`, e eu renomeei para `audit-project-1.md`, `-2.md` e `-3.md`.

### Achados por severidade

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Total | APIs deprecated |
|---|---|---|---|---|---|---|
| code-smells-project | 9 | 5 | 4 | 4 | 22 | nenhuma (a seção do relatório lista o que foi verificado) |
| ecommerce-api-legacy | 5 | 6 | 3 | 4 | 18 | nenhuma |
| task-manager-api | 4 | 3 | 6 | 4 | 17 | `datetime.utcnow()` e `Model.query.get()` |

Relatórios completos: [reports/audit-project-1.md](reports/audit-project-1.md), [reports/audit-project-2.md](reports/audit-project-2.md), [reports/audit-project-3.md](reports/audit-project-3.md).

Dos 10 problemas da minha análise manual (seção A) em cada projeto, a Fase 2 encontrou os 10 nos projetos 1 e 3. No projeto 2 achou 9 inteiros e metade de outro: o cache global apareceu (AP-07), mas o bloco de montagem duplicado do relatório não. Todos bem acima do mínimo de 5.

### Estrutura antes e depois

**code-smells-project** (4 arquivos Python, ~780 linhas, para 30 arquivos e ~1100 linhas)

```
Antes                       Depois
app.py                      app.py               (create_app, composition root)
controllers.py              errors.py
models.py                   database.py          (conexão por requisição)
database.py                 seed.py
                            config/              (settings, constants)
                            models/              (produto, usuario, pedido)
                            controllers/         (produto, usuario, pedido, relatorio, sistema, validators)
                            views/               (Blueprints finos por recurso)
                            middlewares/         (auth, error_handler)
                            services/            (token_service, notification_service)
```

**ecommerce-api-legacy** (3 arquivos JS, ~180 linhas, para 24 arquivos e ~640 linhas)

```
Antes                       Depois
src/app.js                  src/app.js           (createApp, composition root)
src/AppManager.js           src/errors.js
src/utils.js                src/config/          (index, constants)
                            src/database/        (connection com promises, schema e seed)
                            src/models/          (user, course, enrollment, payment, auditLog)
                            src/controllers/     (auth, checkout, report, user)
                            src/routes/index.js
                            src/middlewares/     (auth, errorHandler, asyncHandler)
                            src/services/        (passwordService, tokenService, paymentService)
                            src/utils/           (logger, validators)
```

**task-manager-api** (15 arquivos Python, ~1160 linhas, para 37 arquivos e ~1600 linhas)

```
Antes                       Depois
app.py                      app.py               (create_app, composition root)
database.py                 database.py
seed.py                     errors.py
models/ (3)                 seed.py
routes/ (3)                 config/              (settings, constants)
services/ (1)               models/              (task, user, category, legacy_password)
utils/helpers.py            controllers/         (auth, task, user, category, report, system, validators)
                            routes/              (auth, task, user, category, report, system)
                            middlewares/         (auth, error_handler)
                            services/            (token_service, permissions, notification_service)
                            utils/               (dates, calculations)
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
- **Fase 2, linhas exatas:** o script de verificação comparou cada `arquivo:linha` dos três relatórios com o código original. Resultado: 187 referências no projeto 1, 64 no projeto 2 e 226 no projeto 3, todas válidas (existem e têm código). O script deixou de ler 2 trechos do projeto 1, que são sub-intervalos entre parênteses dentro de intervalos já conferidos.
- **Fase 2, pausa:** nas três execuções a skill parou na pergunta `[y/n]` com o projeto intocado, e a refatoração só começou depois do `y`.
- **Fase 3:** a comparação com o baseline foi feita pela própria skill, e depois eu subi os três apps por conta própria, fazendo login e usando o token (logs abaixo).

### Comparação com o baseline (feita pela skill)

| Projeto | Endpoints | Chamadas comparadas | Idênticas | Diferentes (só mudanças listadas) | Anti-patterns que sobraram |
|---|---|---|---|---|---|
| code-smells-project | 19/19 | 60 | 52 | 8 | nenhum |
| ecommerce-api-legacy | 3/3 | 11 | 8 | 3 | nenhum |
| task-manager-api | 22/22 | 97 | 88 | 9 | nenhum |

Além da comparação, a skill exercitou os fluxos novos: 401 sem token, token inválido e token expirado, 403 por papel, login errado e entradas inválidas. No projeto 3 foram 31 verificações extras, todas passando. Os "diferentes" são as mudanças de comportamento listadas mais abaixo.

### Aplicações rodando depois da refatoração

Subi cada projeto refatorado a partir de uma cópia temporária, com banco descartável, e chamei as rotas com login e token. Nenhum log de boot tem aviso de deprecação (testei com `python -W always`). Os tokens aparecem cortados.

**code-smells-project (Python/Flask)**

```
2026-12-16 23:12:12,123 INFO __main__: Servidor em http://127.0.0.1:5000
 * Serving Flask app 'app'
 * Debug mode: off
2026-12-16 23:12:12,156 INFO werkzeug: WARNING: This is a development server. Do not use it in a production depl
 * Running on http://127.0.0.1:5000
(linhas 'deprecat' no log: 0)

GET    /                                  publica                -> 200  {"endpoints":{"health":"/health","login":"/lo
GET    /health                            publica                -> 200  {"counts":{"pedidos":0,"produtos":10,"usuario
GET    /produtos                          publica                -> 200  {"dados":[{"ativo":1,"categoria":"informatica
GET    /produtos/1                        publica                -> 200  {"dados":{"ativo":1,"categoria":"informatica"
GET    /produtos/busca?q=note             publica                -> 200  {"dados":[{"ativo":1,"categoria":"informatica
GET    /usuarios                          sem token              -> 401  {"erro":"Token ausente"}
POST   /login                             login admin            -> 200  {"dados":{"email":"admin@loja.com","id":1,"no
POST   /login                             login cliente          -> 200  {"dados":{"email":"joao@email.com","id":2,"no
POST   /login                             SQLi                   -> 401  {"erro":"Email ou senha inv\u00e1lidos","suce
POST   /login                             senha errada           -> 401  {"erro":"Email ou senha inv\u00e1lidos","suce
GET    /usuarios                          token invalido         -> 401  {"erro":"Token inv\u00e1lido"}
GET    /usuarios                          cliente                -> 403  {"erro":"Acesso restrito a administradores"}
GET    /usuarios                          admin                  -> 200  {"dados":[{"criado_em":"2026-12-17 02:12:12",
GET    /usuarios/1                        admin                  -> 200  {"dados":{"criado_em":"2026-12-17 02:12:12","
POST   /pedidos                           cliente                -> 201  {"dados":{"pedido_id":1,"total":5999.99},"men
GET    /pedidos                           admin                  -> 200  {"dados":[{"criado_em":"2026-12-17 02:12:13",
GET    /pedidos/usuario/2                 cliente                -> 200  {"dados":[{"criado_em":"2026-12-17 02:12:13",
GET    /relatorios/vendas                 sem token              -> 401  {"erro":"Token ausente"}
GET    /relatorios/vendas                 cliente                -> 403  {"erro":"Acesso restrito a administradores"}
GET    /relatorios/vendas                 admin                  -> 200  {"dados":{"desconto_aplicavel":300.0,"faturam
POST   /admin/query                       admin                  -> 410  {"erro":"Execu\u00e7\u00e3o de SQL arbitr\u00
POST   /admin/reset-db                    admin                  -> 200  {"mensagem":"Banco de dados resetado","sucess
```

**ecommerce-api-legacy (Node/Express)**

```
[2026-12-17T02:12:30.870Z] WARN PAYMENT_GATEWAY_KEY não definida: usando gateway simulado.
[2026-12-17T02:12:30.994Z] INFO Frankenstein LMS rodando na porta 3000...
[2026-12-17T02:12:31.562Z] INFO Processando cartão **** 4444
[2026-12-17T02:12:31.676Z] INFO Processando cartão **** 4444
(linhas 'deprecat' no log: 0)

POST   /api/checkout                      publica                -> 200  {"msg":"Sucesso","enrollment_id":2}
POST   /api/checkout                      recusado               -> 400  Pagamento recusado
GET    /api/admin/financial-report        sem token              -> 401  Token ausente
POST   /api/auth/login                    login aluno            -> 200  {"token":"eyJzdWIi...
POST   /api/auth/login                    login admin            -> 200  {"token":"eyJzdWIi...
POST   /api/auth/login                    senha errada           -> 401  Credenciais inválidas
GET    /api/admin/financial-report        aluno                  -> 403  Acesso restrito a administradores
GET    /api/admin/financial-report        admin                  -> 200  [{"course":"Clean Architecture","revenue":199
DELETE /api/users/2                       sem token              -> 401  Token ausente
DELETE /api/users/2                       aluno                  -> 403  Acesso restrito a administradores
DELETE /api/users/2                       admin                  -> 200  Usuário deletado, junto com suas matrículas e
```

**task-manager-api (Python/Flask)**

```
 * Serving Flask app 'app'
 * Debug mode: off
2026-12-16 23:12:41,519 INFO werkzeug: WARNING: This is a development server. Do not use it in a production depl
 * Running on http://127.0.0.1:5000
2026-12-16 23:12:41,521 INFO werkzeug: Press CTRL+C to quit
(linhas 'deprecat' no log: 0)

GET    /                                  publica                -> 200  {"message":"Task Manager API","version":"1.0"
GET    /health                            publica                -> 200  {"status":"ok","timestamp":"2026-12-16 23:12:
GET    /tasks                             sem token              -> 401  {"error":"Token ausente"}
POST   /login                             login user             -> 200  {"message":"Login realizado com sucesso","tok
POST   /login                             senha errada           -> 401  {"error":"Credenciais inv\u00e1lidas"}
GET    /tasks                             user                   -> 200  [{"category_id":1,"category_name":"Backend","
GET    /tasks/1                           user                   -> 200  {"category_id":1,"created_at":"2026-12-17 02:
GET    /tasks/search?q=a                  user                   -> 200  [{"category_id":1,"created_at":"2026-12-17 02
GET    /tasks/stats                       user                   -> 200  {"cancelled":1,"completion_rate":10.0,"done":
GET    /users                             user                   -> 200  [{"active":true,"created_at":"2026-12-17 02:1
GET    /categories                        user                   -> 200  [{"color":"#3498db","created_at":"2026-12-17
GET    /reports/summary                   user                   -> 200  {"generated_at":"2026-12-17 02:12:42.656934",
GET    /reports/user/1                    user                   -> 200  {"statistics":{"cancelled":0,"completion_rate
POST   /tasks                             user                   -> 201  {"category_id":null,"created_at":"2026-12-17
POST   /tasks                             dado invalido          -> 400  {"error":"T\u00edtulo muito curto"}
PUT    /users/2                           escalar papel          -> 200  {"active":true,"created_at":"2026-12-17 02:12
DELETE /users/2                           user                   -> 200  {"message":"Usu\u00e1rio deletado com sucesso
GET    /tasks                             token invalido         -> 401  {"error":"Token inv\u00e1lido"}
```

No projeto 3 o usuário `joao@email.com` do seed é admin, por isso as rotas de admin responderam 200 no log acima. Repeti o teste com a `maria@email.com`, que não é admin: `GET /users`, `GET /reports/summary`, `PUT /users/1` com `role` e `DELETE /users/1` deram 403.

### Mudanças de comportamento (como a skill listou)

**code-smells-project**
- `POST /login` devolve um `token` assinado (campo `dados.token`) que vale por `TOKEN_TTL_SECONDS`. As rotas protegidas pedem `Authorization: Bearer <token>`: 401 sem token, inválido ou expirado, 403 sem permissão.
- Só admin: `GET /usuarios`, `POST/PUT/DELETE /produtos`, `GET /pedidos`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas` e `POST /admin/reset-db` (que ainda precisa de `ADMIN_ENABLED=true`). Logado: `POST /pedidos` (cliente só para si). Próprio usuário ou admin: `GET /usuarios/<id>` e `GET /pedidos/usuario/<id>`. Públicas: `/`, `/health`, `POST /login`, `POST /usuarios` e a consulta de produtos.
- `POST /admin/query` não executa mais SQL e responde 410.
- Respostas sem `senha`, e `GET /health` sem `secret_key`, `db_path` e `debug`. Login com `' OR '1'='1` dá 401.
- Senhas guardadas com hash. As do seed continuam as mesmas, e senhas antigas em texto ainda entram e são regravadas com hash no login.
- Entrada inválida e erros inesperados dão 400 ou 404 com mensagem clara, e 500 genérico sem o texto da exceção. Host padrão `127.0.0.1` e debug desligado.

**ecommerce-api-legacy**
- Rota nova `POST /api/auth/login` (`email` e `password`, devolve `token`). O admin é criado no boot com `ADMIN_EMAIL` e `ADMIN_PASSWORD`, e a tabela `users` ganhou a coluna `role`.
- `GET /api/admin/financial-report` e `DELETE /api/users/:id` exigem token de admin: 401 sem token, 403 para aluno.
- O delete remove também matrículas e pagamentos, e usuário inexistente dá 404 (antes 200).
- Checkout com pagamento recusado não cria mais o usuário pela metade, e sem `pwd` gera senha aleatória em vez de `123456`.
- `card` que não é texto dá 400 em vez de derrubar a requisição. A ordem do relatório passa a ser por id, e o log mascara o cartão.

**task-manager-api**
- `POST /login` devolve um token real no mesmo campo `token` (antes `fake-jwt-token-<id>`). As rotas de tasks, categorias e usuários pedem `Authorization: Bearer <token>`.
- Só admin: `GET /users`, `GET /reports/summary`, `DELETE /users/<id>`, mudar `role` ou `active` e criar usuário com papel diferente de `user`. Dados de um usuário (`/reports/user/<id>`, edição) só para ele mesmo ou admin.
- `password` não aparece mais nas respostas de usuário e de login. Hashes novos usam scrypt, e contas com MD5 continuam entrando e são migradas no primeiro login.
- `POST /login` sem corpo passou de 415 para 400, e prioridade ou outros campos com tipo inválido dão 400 em vez de 500.
- O `seed.py` agora lê a senha dos usuários de exemplo da variável `SEED_PASSWORD`. Host padrão `127.0.0.1` e debug desligado.

### O que sobrou

Nada nos três projetos: a linha final de cada um foi "Zero anti-patterns remaining" e o campo "Not Fixed" ficou como "none". Um detalhe: no projeto 3 o arquivo `models/legacy_password.py` ainda lê o formato antigo de senha (MD5), só para aceitar o login de contas antigas e trocar pelo hash novo na hora. Isso é a transição documentada acima, e nunca se grava MD5 novo.

### Observações entre stacks

- Os mesmos problemas aparecem nas duas linguagens com outra cara. A SQL Injection do Python é concatenação com f-string, e no Node o equivalente é template string, mas o sintoma é o mesmo.
- O callback hell só existiu no Node. A skill resolveu com um wrapper de promises em volta do `sqlite3` e `async/await`, e o relatório virou uma query com JOIN no lugar de uma query por curso e por matrícula.
- A autenticação foi montada com o que cada stack já tinha: `itsdangerous` (que vem com o Flask) nos projetos Python e `crypto` do Node no projeto 2, sem dependência nova. No projeto 2 não existia login, então a skill criou um endpoint mínimo.
- No Flask a conexão por requisição vai no `g`. No Express as dependências são montadas no `app.js`.
- Nos projetos Python a validação de entrada virou um módulo `validators` compartilhado, e no Node ficou em `utils/validators` com o `errorHandler` central.
- A skill respeitou o que já existia. No projeto 3, que tinha `models/` e `routes/`, ela manteve esses nomes e acrescentou `controllers/`, `config/` e `middlewares/`.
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

Na primeira vez o Claude Code mostra as telas de configuração (tema) e de confiar na pasta. A skill usa Bash, Read, Write e Edit, então ele pede permissão para essas ferramentas ao longo da execução. Nas minhas rodadas eu deixei essas permissões liberadas num `.claude/settings.local.json` da cópia de teste. Também dá para rodar no modo não interativo, em duas chamadas: `claude -p "/refactor-arch" --allowedTools "Read Grep Glob Write Edit Bash"` e depois `claude -p "y" --resume <id da sessão>`.

### Rodar os projetos refatorados

Todos os projetos usam token de login. Veja o `.env.example` de cada um.

**code-smells-project** (porta 5000)

```bash
cd code-smells-project
pip install -r requirements.txt
python app.py
```

O banco `loja.db` é criado no primeiro boot, com dados de exemplo. Faça `POST /login` com `{"email": "admin@loja.com", "senha": "admin123"}`, pegue o `token` em `dados.token` e envie `Authorization: Bearer <token>` nas rotas protegidas. `POST /admin/reset-db` também exige `ADMIN_ENABLED=true`.

**ecommerce-api-legacy** (porta 3000)

```bash
cd ecommerce-api-legacy
npm install
ADMIN_EMAIL=admin@example.com ADMIN_PASSWORD=uma-senha npm start
```

No PowerShell: `$env:ADMIN_EMAIL="admin@example.com"; $env:ADMIN_PASSWORD="uma-senha"; npm start`. Faça `POST /api/auth/login` com esse e-mail e senha, e use o `token` nas rotas `GET /api/admin/financial-report` e `DELETE /api/users/:id`. O arquivo `api.http` tem exemplos.

**task-manager-api** (porta 5000)

```bash
cd task-manager-api
pip install -r requirements.txt
SEED_PASSWORD=uma-senha python seed.py
python app.py
```

No PowerShell: `$env:SEED_PASSWORD="uma-senha"; python seed.py`. Rode o `seed.py` antes do primeiro boot, senão as listagens vêm vazias. Depois faça `POST /login` com `{"email": "joao@email.com", "password": "uma-senha"}` (o João é admin) e use o `token` no header `Authorization`.

### Como validar que a refatoração funcionou

1. Suba o app e chame as rotas principais (`GET /health` nos projetos Flask, `POST /api/checkout` no projeto 2). Para as rotas protegidas, faça o login e use o token. Os exemplos da seção C mostram o resultado esperado.
2. Confira que o boot não imprime erro nem aviso de deprecação (`python -W always app.py` nos projetos Python).
3. Confira os relatórios: `reports/audit-project-N.md` precisa ter pelo menos 5 findings, ao menos um CRITICAL ou HIGH, e cada `File:` com linhas. Para comparar com o código original, use `git show 6d1ce62:<pasta>/<arquivo>` (o commit inicial).
4. Para comparar o comportamento com o original, pegue o commit inicial do repositório, grave as respostas de cada endpoint e compare com as do código refatorado. Esperado: só as diferenças listadas na seção C.

### Ordem sugerida

1. Ler a análise manual (seção A) e o `SKILL.md`.
2. Rodar a skill no `code-smells-project`, o monolito, e olhar o relatório.
3. Repetir no `ecommerce-api-legacy` para ver a mesma skill em outra linguagem.
4. Terminar no `task-manager-api`, que já tinha camadas e é o que tem APIs deprecated.
5. Comparar os relatórios gerados com os de `reports/`.
