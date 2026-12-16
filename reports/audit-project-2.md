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
Description: O objeto `config` guarda `dbUser: "admin_master"`, `dbPass: "senha_super_secreta_prod_123"`, `paymentGatewayKey: "pk_live_1234567890abcdef"` (prefixo de chave live) e `smtpUser` em literais de string. A porta (linha 6) também é fixa.
Impact: Quem lê o repositório obtém a chave do gateway de pagamento e as credenciais do banco; rotacionar exige novo deploy.
Recommendation: Ler tudo de variáveis de ambiente num módulo de config central e criar `.env.example` (PB-01).

### [CRITICAL] God Class / God File (AP-03)
File: src/AppManager.js:4-139
Description: A classe `AppManager` cria a conexão SQLite (7), cria tabelas e faz seed (`initDb`, 10-23), declara as 3 rotas, executa SQL, valida entrada, calcula receita e orquestra checkout/relatório/remoção (`setupRoutes`, 25-138).
Impact: Impossível testar regra, SQL ou rota isoladamente; qualquer mudança afeta tudo.
Recommendation: Separar em config, database, models, controllers e routes (PB-03).

### [CRITICAL] God Class / God File (AP-03)
File: src/utils.js:1-25
Description: O `utils.js` mistura configuração e segredos (1-7), cache global (9, 12-15) e "criptografia" de senha (17-23) num único módulo genérico.
Impact: Três responsabilidades sem relação acopladas; qualquer módulo que precise de uma importa todas.
Recommendation: Dividir em `config`, serviço de cache/log e serviço de senha (PB-03).

### [CRITICAL] Senha armazenada de forma insegura (AP-04)
File: src/utils.js:17-23; src/AppManager.js:18, 68
Description: `badCrypto` concatena 10000 vezes os 2 primeiros caracteres do base64 da senha e devolve `substring(0, 10)`: sem salt, determinístico e reversível (equivale a base64 dos primeiros caracteres). Usa `"123456"` como senha padrão quando `pwd` não vem (68). O seed grava a senha `'123'` em texto puro (18).
Impact: Um vazamento do banco expõe senhas de fato; senhas diferentes com o mesmo prefixo colidem.
Recommendation: Hash com `crypto.scrypt` e salt aleatório, aceitando o formato legado do seed; remover senha padrão (PB-07).

### [CRITICAL] Endpoints perigosos e vazamento de dados sensíveis (AP-05)
File: src/AppManager.js:45
Description: O checkout loga `Processando cartão ${cc} na chave ${config.paymentGatewayKey}`, escrevendo o número completo do cartão e a chave live do gateway no stdout.
Impact: Violação de PCI-DSS/LGPD; chave e cartões ficam em logs.
Recommendation: Remover dados sensíveis dos logs (no máximo últimos 4 dígitos) (PB-08).

### [HIGH] Regra de negócio dentro de controller ou rota (AP-06)
File: src/AppManager.js:28-78, 80-129, 131-137
Description: Os handlers de `/api/checkout` (51 linhas), `/api/admin/financial-report` (50 linhas) e `DELETE /api/users/:id` acessam `this.db` direto, decidem aprovação do pagamento (`cc.startsWith("4")`, 46), criam usuário, calculam receita (109) e orquestram várias entidades.
Impact: Regra não reutilizável nem testável sem subir HTTP e banco.
Recommendation: Mover para controllers/services e models; rotas só mapeiam URL (PB-04).

### [HIGH] Estado global mutável (AP-07)
File: src/utils.js:9-10, 14, 25
Description: `globalCache = {}` é escrito por `logAndCache` (14) e exportado (25); `totalRevenue` é um acumulador global exportado e nunca atualizado.
Impact: Estado compartilhado entre requisições, cresce sem limite e dificulta testes.
Recommendation: Encapsular cache em instância injetada ou remover o que não é usado (PB-05).

### [HIGH] Acoplamento forte sem injeção de dependência (AP-08)
File: src/AppManager.js:2, 7; src/app.js:8-10
Description: O construtor de `AppManager` cria o `sqlite3.Database(':memory:')` (7) e importa `config`/utils direto (2); `app.js` instancia e chama `initDb`/`setupRoutes` sem composition root.
Impact: Impossível trocar o banco ou mockar dependências em teste.
Recommendation: Config e conexão criadas no entry point e injetadas em models/controllers (PB-06).

### [HIGH] Escrita em várias etapas sem transação e sem integridade (AP-09)
File: src/AppManager.js:48-72, 50-61, 131-136
Description: O checkout cria o usuário (69) antes de o pagamento ser processado/recusado (48), e grava enrollment (50), payment (54) e audit_log (57) em chamadas separadas sem transação; falha em `payments` deixa matrícula sem pagamento. O `DELETE` remove só o usuário e a própria mensagem (135) admite matrículas e pagamentos "sujos"; não há `FOREIGN KEY` nas tabelas (12-16).
Impact: Dados órfãos e inconsistentes (matrícula sem pagamento, usuário criado em checkout recusado).
Recommendation: Transação única no checkout e remoção em cascata de enrollments/payments na mesma transação (PB-10).

### [HIGH] Autenticação ou autorização ausente (AP-10)
File: src/AppManager.js:80, 131
Description: `GET /api/admin/financial-report` (relatório financeiro com nomes de alunos) e `DELETE /api/users/:id` não verificam identidade; qualquer cliente anônimo acessa.
Impact: Qualquer pessoa lê dados financeiros e apaga usuários.
Recommendation: Guarda mínimo por token administrativo vindo do ambiente, sem inventar sistema de login; registrar o resto como recomendação (PB-08, PB-12).

### [HIGH] Callback hell e fluxo assíncrono ingerenciável (AP-11)
File: src/AppManager.js:37-77, 83-128
Description: Checkout tem callbacks aninhados em até 6 níveis (37, 40, 50, 54, 57) e mistura `function(){ this.lastID }` com arrows e `self`. O relatório sincroniza com contadores manuais `coursesPending` (86, 97, 120) e `enrPending` (93, 117) em 5 níveis.
Impact: Difícil de ler; um erro interno trava a requisição sem resposta ou envia resposta duplicada.
Recommendation: Promisificar o acesso ao banco e usar async/await com fluxo linear (PB-11).

### [MEDIUM] Query N+1 (AP-12)
File: src/AppManager.js:89-127
Description: Para cada curso roda uma query de matrículas (92); para cada matrícula uma de usuário (104) e outra de pagamento (106): 1 + C + 2·E consultas.
Impact: Custo cresce com o volume de cursos e matrículas.
Recommendation: Consulta única com JOIN agrupada em memória (PB-09).

### [MEDIUM] Validação ausente e erros engolidos (AP-14)
File: src/AppManager.js:57-60, 92-93, 104, 106, 133-135
Description: Callbacks ignoram `err`: audit log (57) responde sucesso mesmo com falha; em 92 `enrollments.length` quebra se houver erro; 104 e 106 ignoram `err`; o `DELETE` (133) responde sucesso sem checar erro nem existência do usuário. O checkout valida só presença dos campos (35), sem formato de e-mail nem tipo de `c_id`.
Impact: Falhas silenciosas, 500 por exceção não tratada, mensagem de sucesso falsa.
Recommendation: Validar entrada e propagar erros ao tratador central (PB-12, PB-13).

### [MEDIUM] Tratamento de erro repetido em cada handler (AP-16)
File: src/AppManager.js:38, 41, 51, 55, 70, 84
Description: Cada ponto monta sua própria resposta de erro em texto puro (`"Erro DB"`, `"Erro Matrícula"`, `"Erro Pagamento"`...) e não existe middleware de erro de 4 argumentos.
Impact: Respostas inconsistentes, sem formato padrão e sem ponto único de log.
Recommendation: Middleware de erro central mantendo status e texto atuais (PB-12).

### [LOW] Magic numbers e magic strings (AP-17)
File: src/AppManager.js:46, 48, 68, 108; src/utils.js:6, 19, 22
Description: Prefixo de cartão aprovado `"4"`, status `"PAID"`/`"DENIED"` repetidos, senha padrão `"123456"`, porta `3000`, `10000` iterações e `substring(0, 10)`.
Impact: Regras de negócio escondidas em literais.
Recommendation: Extrair constantes nomeadas (PB-15).

### [LOW] Nomes ruins (AP-18)
File: src/AppManager.js:29-33, 90, 102; src/utils.js:17
Description: Variáveis internas `u`, `e`, `p`, `cid`, `cc`, `c`, `enr`, e classe genérica `AppManager`/módulo `utils`. Os nomes dos campos do JSON (`usr`, `eml`, `pwd`, `c_id`, `card`) fazem parte do contrato e não mudam.
Impact: Leitura difícil.
Recommendation: Renomear só variáveis internas (PB-16).

### [LOW] Código morto e imports não usados (AP-19)
File: src/AppManager.js:2; src/utils.js:2-3, 5, 10, 25
Description: `totalRevenue` é importado (AppManager.js:2), declarado (utils.js:10) e exportado (25) sem nunca ser lido; `dbUser`, `dbPass` e `smtpUser` nunca são usados.
Impact: Ruído e falsa impressão de funcionalidades.
Recommendation: Remover (PB-16).

### [LOW] Logging improvisado (AP-20)
File: src/AppManager.js:45; src/utils.js:13; src/app.js:13
Description: `console.log` em código de aplicação, incluindo log de cache em `logAndCache`.
Impact: Sem níveis nem controle de saída.
Recommendation: Logger simples centralizado (PB-16).

## Deprecated APIs
None found. Checked: `new Buffer`/`Buffer()`, `req.param`, `body-parser`, `res.send(status)`/`res.json(status, obj)`, `fs.exists`, `url.parse`, `util.isArray`, `crypto.createCipher`, `createHash` em senha (grep em src/*.js, nenhuma ocorrência; `Buffer.from` em utils.js:20 é a API atual), e nenhum DeprecationWarning ao subir o app com `--trace-deprecation`.

## Architecture Notes
Monolítica sem camadas: `app.js` (14 linhas) só sobe o servidor; `AppManager.js` concentra banco, seed, rotas, SQL e regra; `utils.js` mistura config, cache e criptografia. Não há models, controllers, config por ambiente nem tratamento de erro central. A Fase 3 propõe `config/`, `database/`, `models/`, `controllers/`, `routes/`, `middlewares/`, mantendo rotas, status e JSON.

================================
Total: 18 findings
================================
