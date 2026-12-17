# Catálogo de anti-patterns (Fase 2)

Use este catálogo como checklist. Para cada entrada, procure os sinais no código inteiro. Se o sinal aparece, registre um finding com arquivo e linhas exatos.

## Escala de severidade

| Severidade | Critério |
|---|---|
| **CRITICAL** | Falha grave de segurança ou arquitetura: expõe dados sensíveis, permite execução indevida (SQL Injection, credenciais hardcoded) ou viola por completo a separação de responsabilidades (God Class) |
| **HIGH** | Forte violação de MVC ou SOLID que dificulta manutenção e testes: regra de negócio no controller, estado global mutável, acoplamento forte sem injeção de dependência, risco de corrupção de dados |
| **MEDIUM** | Padronização, duplicação, performance moderada e robustez: N+1, validação ausente, error handling repetido, APIs deprecated |
| **LOW** | Legibilidade: nomes ruins, magic numbers, código morto, logging improvisado |

Resumo dos IDs:

| ID | Nome | Severidade |
|---|---|---|
| AP-01 | Credenciais e segredos hardcoded | CRITICAL |
| AP-02 | SQL Injection | CRITICAL |
| AP-03 | God Class / God File | CRITICAL |
| AP-04 | Senha armazenada ou comparada de forma insegura | CRITICAL |
| AP-05 | Endpoints perigosos e vazamento de dados sensíveis | CRITICAL |
| AP-06 | Regra de negócio dentro de controller ou rota | HIGH |
| AP-07 | Estado global mutável | HIGH |
| AP-08 | Acoplamento forte sem injeção de dependência | HIGH |
| AP-09 | Escrita em várias etapas sem transação e sem integridade | HIGH |
| AP-10 | Autenticação ou autorização ausente ou simulada | HIGH |
| AP-11 | Callback hell e fluxo assíncrono ingerenciável | HIGH |
| AP-12 | Query N+1 | MEDIUM |
| AP-13 | Lógica duplicada | MEDIUM |
| AP-14 | Validação ausente ou inconsistente, erros engolidos | MEDIUM |
| AP-15 | API deprecated ou obsoleta | MEDIUM |
| AP-16 | Tratamento de erro repetido em cada handler | MEDIUM |
| AP-17 | Magic numbers e magic strings | LOW |
| AP-18 | Nomes ruins | LOW |
| AP-19 | Código morto e imports não usados | LOW |
| AP-20 | Logging improvisado e condicionais verbosas | LOW |

Nem todo anti-pattern existe em todo projeto. Reporte só o que encontrar.

---

## CRITICAL

### AP-01 Credenciais e segredos hardcoded
**Definição:** senhas, chaves de API, secret keys, tokens, usuários de banco ou SMTP escritos direto no código.

**Sinais de detecção:**
- Atribuições a nomes como `SECRET_KEY`, `secret`, `password`, `pass`, `passwd`, `pwd`, `api_key`, `token`, `private_key`, `smtp_password`, `paymentGatewayKey` com literal de string
- Prefixos conhecidos de chave: `pk_live_`, `sk_live_`, `AKIA`, `ghp_`, `xox`
- `app.config["SECRET_KEY"] = "..."`, `config = { dbPass: "..." }`
- Credenciais de e-mail/SMTP em construtores de serviços
- Strings de conexão com usuário e senha embutidos

**Impacto:** quem lê o repositório ganha acesso ao sistema; rotacionar a chave exige novo deploy.
**Playbook:** PB-01.

### AP-02 SQL Injection
**Definição:** consulta SQL montada concatenando ou interpolando dados vindos do usuário.

**Sinais de detecção:**
- Concatenação com `+` dentro de `execute(`, `query(`, `run(`, `get(`, `all(`
- f-strings, `.format()`, `%` em strings SQL: `f"SELECT ... {x}"`, `"... %s" % x`
- Template literals com SQL: `` `SELECT ... ${x}` ``
- `LIKE '%" + termo + "%'`
- `str(id)` concatenado em `WHERE id = `
- Construção dinâmica de filtros por concatenação (`query += " AND ..."`)

**Não confunda com:** queries com placeholders (`?`, `%s` passado como segundo argumento, `:nome`) e bind do ORM.

**Impacto:** leitura, alteração e destruição arbitrária de dados; bypass de login.
**Playbook:** PB-02.

### AP-03 God Class / God File
**Definição:** um arquivo ou classe concentra várias responsabilidades de camadas diferentes: rotas, acesso a dados, regra de negócio, validação, formatação e/ou configuração.

**Sinais de detecção:**
- Arquivo que declara rotas e executa SQL
- Classe que cria o banco, popula seed, define rotas e implementa regras (ex.: uma classe `Manager` com `initDb` + `setupRoutes`)
- Um único `models` com SQL, validação, cálculo de relatórios e formatação para 3 ou mais domínios
- Arquivo com mais de ~300 linhas misturando camadas, ou método com mais de ~60 linhas e vários níveis de aninhamento
- `utils` que guarda config, cache global e segurança juntos

**Impacto:** impossível testar em isolamento, qualquer mudança afeta tudo.
**Playbook:** PB-03.

### AP-04 Senha armazenada ou comparada de forma insegura
**Definição:** senha em texto puro, hash fraco sem salt ou criptografia caseira.

**Sinais de detecção:**
- Coluna de senha recebendo o valor recebido sem hash
- SQL comparando senha em texto: `WHERE ... senha = '...'`
- `hashlib.md5`, `hashlib.sha1`, `md5(`, `createHash('md5')`, `createHash('sha1')` aplicados a senha
- Funções de "criptografia" artesanais (base64, loops de concatenação, substring de hash)
- Senha com valor padrão (`"123456"`) quando não informada
- Seeds com senhas fracas gravadas em texto

**Impacto:** vazamento do banco expõe todas as senhas; hash fraco é revertido em segundos.
**Playbook:** PB-07.
**Hash legado:** se já existem senhas gravadas com o formato antigo, a aplicação pode ler esse formato só para validar o login e regravar na hora com o hash novo. Isso é uma transição, não um anti-pattern remanescente, desde que a leitura do formato antigo fique isolada numa função, nunca grave hash fraco e esteja listada em "Behavior Changes". Nos dados de seed a skill grava já o hash novo, sem depender do formato antigo.

### AP-05 Endpoints perigosos e vazamento de dados sensíveis
**Definição:** rotas que dão poder excessivo sem proteção, ou dados sensíveis saindo em respostas e logs.

**Sinais de detecção:**
- Rotas `/admin/...` sem autenticação, principalmente as que executam SQL arbitrário recebido no corpo ou apagam tabelas
- Respostas incluindo `password`, `senha`, `secret_key`, caminho do banco, flags de debug
- Serialização de usuário com o campo de senha (`to_dict` ou `SELECT *` devolvido direto)
- Logs com número de cartão, senha, token ou chave de API
- `debug=True` ou `DEBUG = True` fixo, `host="0.0.0.0"` em código de produção
- Mensagens de exceção cruas (`str(e)`) devolvidas ao cliente
- Endpoint de health check expondo configuração

**Impacto:** execução remota de SQL, perda de dados, vazamento de credenciais, violação de PCI/LGPD.
**Playbook:** PB-08.

---

## HIGH

### AP-06 Regra de negócio dentro de controller ou rota
**Definição:** o handler HTTP decide regras de domínio, calcula valores, monta queries ou orquestra várias entidades.

**Sinais de detecção:**
- Handler com mais de ~30 linhas
- Cálculo (totais, descontos, estatísticas, taxas) dentro de função de rota
- Handler que acessa `db.session`, `Model.query` ou SQL diretamente
- Regras de status, permissões e transições dentro da rota
- Notificações disparadas dentro do handler
- Repetição das mesmas condições de domínio em várias rotas

**Impacto:** regra não é reutilizável nem testável sem subir HTTP.
**Playbook:** PB-04.

### AP-07 Estado global mutável
**Definição:** variáveis de módulo que guardam estado da aplicação e são alteradas em runtime.

**Sinais de detecção:**
- `global x` em funções, variável de módulo `conexao = None` reatribuída
- Conexão única de banco compartilhada em variável global
- Objetos de cache em escopo de módulo (`globalCache = {}`) escritos por funções
- Contadores e acumuladores globais (`totalRevenue`)
- Singletons criados na importação com estado mutável

**Impacto:** efeitos colaterais entre requisições, testes que dependem de ordem, problemas de concorrência.
**Playbook:** PB-05.

### AP-08 Acoplamento forte sem injeção de dependência
**Definição:** classes e funções criam ou importam diretamente suas dependências concretas, impedindo troca e teste.

**Sinais de detecção:**
- `new Database()`/`sqlite3.connect()` dentro de construtor ou função de negócio
- Serviço instanciando outro serviço internamente (`NotificationService()` dentro de rota)
- Controller importando o módulo de banco em vez de receber um model
- Configuração lida de dentro de classes de domínio em vez de recebida
- Composition root inexistente: ninguém monta o grafo de objetos num lugar só

**Impacto:** impossível mockar, testes exigem infraestrutura real.
**Playbook:** PB-06.

### AP-09 Escrita em várias etapas sem transação e sem integridade
**Definição:** operação que altera várias tabelas sem atomicidade, ou remoção que deixa registros órfãos.

**Sinais de detecção:**
- Sequência de `INSERT`/`UPDATE` em tabelas diferentes com `commit` só no fim sem tratamento de falha (ou commits parciais)
- Retorno antecipado de erro depois de já ter gravado parte dos dados
- Verificação de estoque ou saldo feita separada da atualização (condição de corrida)
- `DELETE` de entidade pai sem tratar filhos, ou mensagem admitindo "dados sujos"
- Remoção manual de filhos em loop sem transação única
- Chaves estrangeiras declaradas sem `ON DELETE` e sem enforcement

**Cuidado com falso positivo:** em projeto com ORM, apagar o pai pode já anular ou apagar os filhos pelo `relationship`/`backref`/`cascade` (SQLAlchemy, Hibernate, Sequelize `onDelete`). Antes de registrar "deixa órfãos", leia as declarações de relacionamento nos models e, se ainda houver dúvida, confirme com uma execução descartável (banco temporário, nada gravado no projeto). Só registre o finding quando o comportamento estiver confirmado.

**Impacto:** dados inconsistentes, pedido sem itens, matrícula sem pagamento, estoque negativo.
**Playbook:** PB-10.

### AP-10 Autenticação ou autorização ausente ou simulada
**Definição:** rotas sensíveis abertas, ou autenticação que só finge funcionar.

**Sinais de detecção:**
- Token fixo ou previsível: `'fake-jwt-token-' + id`
- Nenhuma verificação de identidade em rotas de administração, relatórios financeiros e remoção de usuários
- Campo de papel (`role`, `tipo`) sem uso em checagens
- Login que devolve dados mas nada valida nas rotas seguintes
- Alterar `role`/`active` de qualquer usuário sem restrição

**Impacto:** qualquer pessoa executa operações administrativas.
**Playbook:** PB-08 (guardas), PB-12 (middleware).
**Atenção:** o finding só é considerado corrigido quando existe autenticação de verdade: token assinado e com expiração, validado por middleware, e papel admin checado nas rotas sensíveis (PB-08). Se o projeto não tem endpoint de login, a skill cria um mínimo, usando as credenciais que já existem no banco.

### AP-11 Callback hell e fluxo assíncrono ingerenciável
**Definição:** callbacks aninhados em 3 ou mais níveis, contadores manuais para saber quando terminou, erros ignorados nos níveis internos.

**Sinais de detecção:**
- Callbacks dentro de callbacks (`db.get(..., (err, x) => { db.get(..., ...`)
- Variáveis `pending--` para sincronizar chamadas paralelas
- `if (err)` ausente em callbacks internos
- Mistura de `function(){ this.lastID }` e arrow functions por causa do `this`
- Resposta enviada de dentro de um aninhamento profundo

**Impacto:** código difícil de ler, respostas duplicadas ou nunca enviadas, erros silenciosos.
**Playbook:** PB-11.
**Aplicável a:** JavaScript, e equivalentes em outras linguagens com callbacks encadeados.

---

## MEDIUM

### AP-12 Query N+1
**Definição:** uma consulta para a lista e mais uma (ou mais) para cada item.

**Sinais de detecção:**
- Consulta dentro de `for`/`forEach`/`map` que usa o id do item
- `Model.query.get(x.fk_id)` dentro de loop
- Acesso a relacionamento lazy em loop (`len(u.tasks)` para cada usuário)
- `COUNT(*)` por item dentro de loop
- Cursores aninhados (`cursor2`, `cursor3`)

**Impacto:** custo cresce com o número de registros (1 + N, ou 1 + N + N*M).
**Playbook:** PB-09.

### AP-13 Lógica duplicada
**Definição:** o mesmo bloco ou regra copiado em vários lugares.

**Sinais de detecção:**
- Mesmo cálculo (ex.: "está atrasada") em 3 ou mais pontos
- Serialização manual de entidade campo a campo repetida em várias funções
- Validações idênticas em criar e atualizar
- Mesma lista de valores válidos (status, categorias, papéis) escrita em vários arquivos
- Helper existente que as rotas ignoram e reimplementam

**Impacto:** correção em um lugar esquece os outros; comportamento diverge.
**Playbook:** PB-13.

### AP-14 Validação ausente ou inconsistente, erros engolidos
**Definição:** entrada do usuário usada sem checagem, validação diferente entre rotas, exceções capturadas sem tratamento real.

**Sinais de detecção:**
- Acesso a `dados["campo"]` ou `body.campo` sem checar se o corpo existe ou tem o tipo certo
- Conversões `int()`/`float()` sem tratar `ValueError`
- Comparações numéricas com valor que pode ser string (`priority < 1`)
- `except:` sem tipo, `except Exception: pass`, `catch (e) {}`
- Callback que ignora `err`
- Atualização que valida menos campos que a criação
- Rotas sem checagem de existência do recurso

**Impacto:** respostas 500 para entrada inválida, dados incorretos gravados, falhas silenciosas.
**Playbook:** PB-12, PB-13.

### AP-15 API deprecated ou obsoleta
**Definição:** uso de função, método, módulo ou padrão marcado como obsoleto, com substituto moderno disponível. Esta categoria é obrigatória na auditoria: sempre tem seção própria no relatório.

**Sinais de detecção por ecossistema (lista base, complemente com o que encontrar no código):**

| Ecossistema | Obsoleto | Substituto |
|---|---|---|
| Python | `datetime.utcnow()`, `datetime.utcfromtimestamp()` | `datetime.now(timezone.utc)` |
| Python | `Model.query.get(id)` (SQLAlchemy 2.x, legado) | `db.session.get(Model, id)` |
| Python | `Query.get`, `session.query(...)` em projeto novo | `db.session.execute(select(...))` / `db.session.get` |
| Flask | `@app.before_first_request` (removido no 2.3) | inicialização na factory ou `with app.app_context()` |
| Flask | `flask.json.JSONEncoder` customizado | `app.json` provider |
| Python | `import imp`, `distutils`, `asyncio.get_event_loop()` solto | `importlib`, `setuptools`, `asyncio.run` |
| Python | `os.popen`, `string.format` sem necessidade | `subprocess.run` |
| Python | `hashlib.md5` para senha | `werkzeug.security` / `bcrypt` / `argon2` |
| Node | `new Buffer(x)`, `Buffer(x)` | `Buffer.from(x)` |
| Node | `req.param('x')` | `req.params.x`, `req.query.x`, `req.body.x` |
| Node | `res.send(status)` com número, `res.json(status, obj)` | `res.status(code).send(...)` / `.json(...)` |
| Node | `body-parser` em Express 4.16+ | `express.json()`, `express.urlencoded()` |
| Node | `request` (pacote arquivado) | `fetch` nativo, `axios`, `undici` |
| Node | `fs.exists`, `url.parse`, `util.isArray`, `crypto.createCipher` | `fs.existsSync`/`access`, `new URL()`, `Array.isArray`, `createCipheriv` |
| Node | `crypto.pbkdf2Sync` com poucas iterações, `createHash('md5')` para senha | `crypto.scrypt` / `bcrypt` / `argon2` |
| Java | `new Date()`, `Thread.stop`, `finalize()` | `java.time`, interrupção, `Cleaner` |
| PHP | `mysql_*` | PDO / `mysqli` |

**O que NÃO entra aqui:** só é deprecated o que tem aviso oficial de deprecação ou remoção (documentação, changelog ou warning do runtime). Prática ruim não é API deprecated: `debug=True` fixo é AP-05, callbacks aninhados são AP-11, `var` é estilo (AP-18). Se nada da tabela aparecer, a seção do relatório diz "None found" e lista o que foi verificado.

**Como encontrar:** busque cada padrão da tabela nos arquivos, e verifique também avisos de deprecação que o runtime emite ao subir o app (`DeprecationWarning`, `(node:...) DeprecationWarning`).

**Impacto:** quebra em upgrades do runtime ou da biblioteca, comportamento incorreto (ex.: datetime ingênuo em UTC).
**Playbook:** PB-14.

### AP-16 Tratamento de erro repetido em cada handler
**Definição:** cada handler repete o mesmo `try/except` ou `try/catch` que transforma exceção em resposta, em vez de um tratador central.

**Sinais de detecção:**
- Mesmo bloco `except Exception as e: return jsonify({"erro": str(e)}), 500` em 5 ou mais funções
- Falta de `errorhandler` (Flask) ou middleware de erro de 4 argumentos (Express)
- Formatos de erro diferentes entre rotas (`{"erro":...}` numa, `{"error":...}` noutra, texto puro noutra)
- Handlers async sem forma de propagar erro ao middleware

**Impacto:** inconsistência de respostas, vazamento de detalhes internos, manutenção cara.
**Playbook:** PB-12.

---

## LOW

### AP-17 Magic numbers e magic strings
**Definição:** valores literais com significado de negócio espalhados pelo código.

**Sinais de detecção:**
- Limites e faixas numéricas (`> 10000`, `* 0.1`, `<= 5`, `10000` iterações)
- Listas de valores permitidos escritas no meio da função (status, categorias, papéis)
- Prefixos e códigos ("4" para cartão aprovado, `"PAID"`, `"DENIED"`)
- Portas, tamanhos mínimos e máximos, timeouts

**Playbook:** PB-15.

### AP-18 Nomes ruins
**Definição:** nomes que não dizem o que são.

**Sinais de detecção:**
- Variáveis de uma letra fora de contadores de loop (`u`, `e`, `p`, `cc`, `cid`)
- Abreviações opacas (`eml`, `pwd`, `usr`, `c_id`, `enr`, `cursor2`, `cursor3`)
- Nomes genéricos (`data`, `result`, `res2`, `Manager`, `helpers`, `utils` guardando de tudo)
- Mistura de idiomas ou de estilos (`snake_case` com `camelCase`) na mesma camada

**Cuidado:** nomes que aparecem no contrato externo (campos do JSON de entrada) não podem ser renomeados; renomeie só a variável interna.
**Playbook:** PB-16.

### AP-19 Código morto e imports não usados
**Definição:** código que nunca roda ou nunca é lido.

**Sinais de detecção:**
- Imports sem uso (`import json, os, sys` que ninguém chama)
- Funções, classes e constantes sem nenhuma referência
- Variáveis atribuídas e não lidas (`totalRevenue`, `notifications` que ninguém consulta)
- Parâmetros ignorados
- Código comentado
- Helpers prontos que as rotas não chamam
- Dependências no manifesto que nada importa

**Playbook:** PB-16.

### AP-20 Logging improvisado e condicionais verbosas
**Definição:** `print`/`console.log` no lugar de logging, e estruturas que dizem em 8 linhas o que cabe em 1.

**Sinais de detecção:**
- `print(` / `console.log(` em código de aplicação
- Mensagens de "notificação" simuladas por print (`ENVIANDO EMAIL...`)
- `if cond: return True else: return False`
- Pirâmides de `if` aninhados que poderiam ser uma expressão
- Concatenação de string para log em vez de formatação

**Playbook:** PB-16.
