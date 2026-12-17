================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express ^4.18.2
Files:   3 analyzed | ~180 lines of code

## Summary
CRITICAL: 5 | HIGH: 6 | MEDIUM: 3 | LOW: 4

## Findings

### [CRITICAL] Credenciais e segredos hardcoded (AP-01)
File: src/utils.js:2-5
Description: O objeto `config` guarda `dbUser: "admin_master"`, `dbPass: "senha_super_secreta_prod_123"`, `paymentGatewayKey: "pk_live_1234567890abcdef"` (prefixo de chave live) e `smtpUser` como literais no código.
Impact: Quem lê o repositório obtém a chave live do gateway de pagamento e as credenciais de banco; rotacionar exige novo deploy.
Recommendation: Ler segredos de variáveis de ambiente num módulo de config e criar `.env.example` (PB-01).

### [CRITICAL] God Class / God File (AP-03)
File: src/AppManager.js:4-139
Description: A classe `AppManager` cria o banco (`constructor`, linha 7), define schema e seed (`initDb`, 10-23) e declara as três rotas com SQL, regras de pagamento e relatório (`setupRoutes`, 25-138). `setupRoutes` tem ~113 linhas com até 8 níveis de aninhamento.
Impact: Impossível testar rotas, regra ou dados isoladamente; qualquer mudança afeta tudo.
Recommendation: Separar em config, database, models, controllers, routes e middlewares (PB-03).

### [CRITICAL] God Class / God File (AP-03)
File: src/utils.js:1-25
Description: `utils.js` mistura configuração e segredos (1-7), cache global (9, 12-15) e "criptografia" de senha (17-23) num módulo só.
Impact: Três responsabilidades sem relação evoluem juntas e todo arquivo importa o módulo inteiro.
Recommendation: Dividir em módulo de config, serviço de senha e (se necessário) cache injetável (PB-03).

### [CRITICAL] Senha armazenada ou comparada de forma insegura (AP-04)
File: src/utils.js:17-23; src/AppManager.js:18, 68-69
Description: `badCrypto` concatena 10000 vezes os 2 primeiros caracteres do base64 da senha e devolve `substring(0, 10)`: sem salt, reversível e com colisões. Em `AppManager.js:68` a senha padrão é `"123456"` quando `pwd` não vem; a linha 18 grava a senha seed `'123'` em texto puro.
Impact: Qualquer senha de 2 caracteres iniciais iguais gera o mesmo hash; vazamento do banco expõe todas as senhas.
Recommendation: Usar hash com salt (crypto.scrypt), semear usuário já com hash novo e remover senha padrão (PB-07).

### [CRITICAL] Endpoints perigosos e vazamento de dados sensíveis (AP-05)
File: src/AppManager.js:45
Description: O checkout loga o número completo do cartão (`cc`) e a chave do gateway (`config.paymentGatewayKey`) com `console.log`.
Impact: Dados de cartão e chave live ficam em logs: violação de PCI/LGPD.
Recommendation: Remover cartão e chave do log; logar apenas dado mascarado (PB-08).

### [HIGH] Regra de negócio dentro de controller ou rota (AP-06)
File: src/AppManager.js:28-78, 80-129, 131-137
Description: Os handlers acessam `this.db` direto e decidem regras: aprovação de pagamento por prefixo do cartão (46), criação implícita de usuário (66-75), matrícula + pagamento + auditoria (50-61) e cálculo de receita por curso (108-110). O handler de checkout tem ~50 linhas.
Impact: Regra não é reutilizável nem testável sem subir HTTP.
Recommendation: Mover fluxo para controllers/services e SQL para models (PB-04).

### [HIGH] Estado global mutável (AP-07)
File: src/utils.js:9-10, 12-15, 25; src/AppManager.js:2, 59
Description: `globalCache = {}` é escrito por `logAndCache` (14), chamado em `AppManager.js:59`; `totalRevenue` é variável global exportada.
Impact: Estado compartilhado entre requisições, cresce sem limite e não é testável.
Recommendation: Remover estado global; se o cache for necessário, instância injetada (PB-05).

### [HIGH] Acoplamento forte sem injeção de dependência (AP-08)
File: src/AppManager.js:2, 7; src/app.js:3, 8-10
Description: `AppManager` instancia `new sqlite3.Database(':memory:')` no construtor e importa `config` e utilitários diretamente; `app.js` cria o manager e chama `initDb`/`setupRoutes` sem composition root.
Impact: Não dá para trocar o banco ou mockar dependências em testes.
Recommendation: Montar o grafo de objetos num único ponto e injetar db/models/controllers (PB-06).

### [HIGH] Escrita em várias etapas sem transação e sem integridade (AP-09)
File: src/AppManager.js:50-61, 69-71, 131-136
Description: O checkout grava usuário (69), matrícula (50), pagamento (54) e auditoria (57) em `run`s separados sem transação; falha no meio deixa matrícula sem pagamento. O `DELETE /api/users/:id` (133) só apaga o usuário e a resposta da linha 135 admite que matrículas e pagamentos ficam "sujos"; as tabelas (12-16) não têm FK nem cascade.
Impact: Registros órfãos e dados inconsistentes.
Recommendation: Transação única no checkout e remoção em cascata transacional na exclusão (PB-10).

### [HIGH] Autenticação ou autorização ausente ou simulada (AP-10)
File: src/AppManager.js:80, 131
Description: `GET /api/admin/financial-report` e `DELETE /api/users/:id` não verificam identidade nem papel; não existe login nem coluna de papel na tabela `users` (12).
Impact: Qualquer pessoa lê o relatório financeiro e apaga usuários.
Recommendation: Criar login mínimo, token assinado com expiração, middleware de autenticação e de admin (PB-08, PB-12).

### [HIGH] Callback hell e fluxo assíncrono ingerenciável (AP-11)
File: src/AppManager.js:37-77, 83-128
Description: Checkout com callbacks aninhados em 6 níveis (37, 40, 50, 54, 57) misturando `function(){ this.lastID }` com arrows e `self`; o relatório usa contadores manuais `coursesPending`/`enrPending` (86, 93, 117, 120) e `err` não é checado em 57, 92, 104, 106.
Impact: Respostas duplicadas ou nunca enviadas e erros silenciosos (em 92, `enrollments` indefinido derruba o processo se a query falhar).
Recommendation: Promisificar o acesso ao banco e usar async/await (PB-11).

### [MEDIUM] Query N+1 (AP-12)
File: src/AppManager.js:89-125
Description: Para cada curso há uma query de matrículas (92); para cada matrícula, outra de usuário (104) e outra de pagamento (106): 1 + N + 2M consultas.
Impact: Custo cresce com cursos e matrículas.
Recommendation: Uma consulta com JOIN agrupada em memória (PB-09).

### [MEDIUM] Validação ausente ou inconsistente, erros engolidos (AP-14)
File: src/AppManager.js:35, 46, 57, 92, 104, 106, 133-135
Description: O corpo é validado só por presença (35); `cc.startsWith` (46) lança erro se `card` não for string; `err` é ignorado em 57, 92, 104, 106 e 133; o DELETE responde sucesso mesmo se o usuário não existir ou o SQL falhar.
Impact: 500 para entrada inválida e sucesso falso em falhas.
Recommendation: Validar tipos na entrada, checar existência e propagar erros (PB-12, PB-13).

### [MEDIUM] Tratamento de erro repetido em cada handler (AP-16)
File: src/AppManager.js:35, 38, 41, 48, 51, 55, 70, 84, 135; src/app.js:5-14
Description: Cada ponto devolve `res.status(...).send("texto")` com mensagens soltas em texto puro; não há middleware de erro de 4 argumentos em `app.js`.
Impact: Respostas inconsistentes e manutenção cara.
Recommendation: Erros de domínio + middleware central de erro (PB-12).

### [LOW] Magic numbers e magic strings (AP-17)
File: src/utils.js:19, 21, 22; src/AppManager.js:46, 48, 68, 98, 108, 113
Description: `10000` iterações, `substring(0, 2)` e `(0, 10)`; prefixo `"4"` de cartão aprovado, status `"PAID"`/`"DENIED"`, senha padrão `"123456"` e `'Unknown'`.
Impact: Regras de negócio escondidas em literais.
Recommendation: Extrair constantes nomeadas (PB-15).

### [LOW] Nomes ruins (AP-18)
File: src/AppManager.js:26, 29-33, 92-102, 104
Description: Variáveis `u`, `e`, `p`, `cid`, `cc`, `enr`, `self`, `c`, e a classe genérica `AppManager`; arquivo `utils.js` guarda de tudo. (Campos JSON `usr`, `eml`, `pwd`, `c_id`, `card` fazem parte do contrato e não mudam.)
Impact: Dificulta a leitura do fluxo.
Recommendation: Renomear variáveis internas e módulos (PB-16).

### [LOW] Código morto e imports não usados (AP-19)
File: src/AppManager.js:2; src/utils.js:3-5, 10, 25
Description: `totalRevenue` é importado (AppManager.js:2) e nunca usado; `globalCache` é exportado mas ninguém lê; `config.dbUser`, `dbPass` e `smtpUser` nunca são usados.
Impact: Ruído e falsa impressão de funcionalidades.
Recommendation: Remover (PB-16).

### [LOW] Logging improvisado e condicionais verbosas (AP-20)
File: src/AppManager.js:45; src/utils.js:13; src/app.js:13
Description: `console.log` direto para processamento de cartão, cache e boot do servidor.
Impact: Sem níveis nem formato padronizado.
Recommendation: Logger central simples (PB-16).

## Deprecated APIs
None found. Checked: `new Buffer`/`Buffer()` (o código usa `Buffer.from`), `req.param`, `body-parser` (usa `express.json()`), `res.send(status)`, `fs.exists`, `url.parse`, `util.is*`, `crypto.createCipher` e avisos de deprecação ao subir o app com `node --trace-deprecation`.

## Architecture Notes
Monolítica: 3 arquivos (`app.js`, `AppManager.js`, `utils.js`); `AppManager.js` mistura banco, seed, rotas, SQL e regras. Não há camadas de config, models, controllers, middlewares ou erro central. Na Fase 3 será criada estrutura MVC (config, database, models, controllers, routes, middlewares), com autenticação JWT-like mínima, hash scrypt e transações.

================================
Total: 18 findings
================================
