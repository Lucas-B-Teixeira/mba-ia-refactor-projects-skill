# Playbook de refatoração (Fase 3)

Cada padrão mostra a transformação. Os exemplos estão em Python e JavaScript, mas a ideia vale para qualquer stack: traduza para o idioma do projeto, não copie o exemplo cegamente. Mantenha sempre o contrato externo (rotas, status, formato do JSON) descrito no `SKILL.md`.

| ID | Padrão | Resolve |
|---|---|---|
| PB-01 | Extrair configuração para módulo de config | AP-01 |
| PB-02 | Parametrizar queries | AP-02 |
| PB-03 | Separar God Class/File em camadas | AP-03 |
| PB-04 | Mover regra de negócio do controller/rota | AP-06 |
| PB-05 | Eliminar estado global | AP-07 |
| PB-06 | Injeção de dependência e composition root | AP-08 |
| PB-07 | Hash seguro de senha | AP-04 |
| PB-08 | Proteger endpoints perigosos e limpar dados sensíveis | AP-05, AP-10 |
| PB-09 | Eliminar N+1 | AP-12 |
| PB-10 | Transações e integridade | AP-09 |
| PB-11 | Callbacks para async/await | AP-11 |
| PB-12 | Tratamento de erro centralizado e validação | AP-14, AP-16, AP-10 |
| PB-13 | Remover duplicação | AP-13, AP-14 |
| PB-14 | Trocar APIs deprecated | AP-15 |
| PB-15 | Constantes no lugar de magic values | AP-17 |
| PB-16 | Nomes, código morto e logging | AP-18, AP-19, AP-20 |

---

## PB-01 Extrair configuração para módulo de config

**Antes (Python):**
```python
app = Flask(__name__)
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
app.config["DEBUG"] = True
...
app.run(host="0.0.0.0", port=5000, debug=True)
```

**Depois:**
```python
# config/settings.py
import os
import secrets

class Settings:
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    DEBUG = os.environ.get("DEBUG", "false").lower() == "true"
    HOST = os.environ.get("HOST", "127.0.0.1")
    PORT = int(os.environ.get("PORT", "5000"))
    DB_PATH = os.environ.get("DB_PATH", "loja.db")
```
```python
# app.py
app.config.from_object(Settings)
app.run(host=Settings.HOST, port=Settings.PORT, debug=Settings.DEBUG)
```

**Antes (JavaScript):**
```js
const config = { dbPass: "senha_super_secreta_prod_123", paymentGatewayKey: "pk_live_1234", port: 3000 };
```

**Depois:**
```js
// src/config/index.js
module.exports = {
  port: Number(process.env.PORT) || 3000,
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',
  smtpUser: process.env.SMTP_USER || '',
};
```

Passos: liste todos os literais sensíveis e ambientais; leve cada um para o config lido de variável de ambiente; segredo sem default real; crie `.env.example`; apague o que não é usado (ex.: `dbUser`/`dbPass` de um banco que o app nem usa).

---

## PB-02 Parametrizar queries

**Antes:**
```python
cursor.execute("SELECT * FROM produtos WHERE id = " + str(id))
cursor.execute("INSERT INTO produtos (nome, preco) VALUES ('" + nome + "', " + str(preco) + ")")
query += " AND (nome LIKE '%" + termo + "%')"
```

**Depois:**
```python
cursor.execute("SELECT * FROM produtos WHERE id = ?", (id,))
cursor.execute("INSERT INTO produtos (nome, preco) VALUES (?, ?)", (nome, preco))

clauses, params = ["1=1"], []
if termo:
    clauses.append("(nome LIKE ? OR descricao LIKE ?)")
    params += [f"%{termo}%", f"%{termo}%"]
if categoria:
    clauses.append("categoria = ?")
    params.append(categoria)
cursor.execute("SELECT * FROM produtos WHERE " + " AND ".join(clauses), params)
```

**JavaScript:** o driver já aceita `?`, só garanta que nunca haja template literal com dado do usuário:
```js
db.get('SELECT * FROM users WHERE email = ?', [email], cb);
```

Regras: placeholders para **valores**; nomes de tabela e coluna nunca vêm do usuário (se precisar de coluna dinâmica, valide contra uma lista fixa); o `+ " AND ..."` só concatena trechos fixos, nunca valores.

---

## PB-03 Separar God Class/File em camadas

Procedimento:

1. Liste as responsabilidades do arquivo: rotas, SQL, regras, validação, formatação, seed, config.
2. Agrupe por entidade/domínio (produtos, usuários, pedidos...).
3. Para cada domínio crie `models/<dominio>`, `controllers/<dominio>` e `routes/<dominio>`.
4. Mova cada função para a camada dela, sem mudar o comportamento. Só depois corrija o resto (queries, erros).
5. Deixe o arquivo original apenas como entry point, ou apague-o se ficou vazio.

**Antes (JavaScript):** uma classe faz tudo
```js
class AppManager {
  initDb() { /* cria tabelas e seed */ }
  setupRoutes(app) {
    app.post('/api/checkout', (req, res) => { /* validação, SQL, pagamento, resposta */ });
    app.get('/api/admin/financial-report', ...);
    app.delete('/api/users/:id', ...);
  }
}
```

**Depois:**
```
src/
├── app.js                       # monta tudo
├── config/index.js
├── database/connection.js       # abre banco, schema, seed
├── models/{user,course,enrollment,payment,auditLog}Model.js
├── controllers/{checkout,report,user}Controller.js
├── routes/index.js
└── middlewares/errorHandler.js
```

**Para projeto já em camadas (Python):** não crie tudo de novo. Se `routes/task_routes.py` tem SQL e regras, crie `controllers/task_controller.py` e `Task` ganha os métodos de consulta; a rota passa a ter 1 ou 2 linhas.

---

## PB-04 Mover regra de negócio do controller/rota

**Antes:**
```python
@task_bp.route('/tasks', methods=['POST'])
def create_task():
    data = request.get_json()
    if not data.get('title'): return jsonify({'error': 'Título é obrigatório'}), 400
    ...  # 60 linhas validando, buscando user, criando Task, commit
    db.session.add(task); db.session.commit()
    return jsonify(task.to_dict()), 201
```

**Depois:**
```python
# routes/task_routes.py
@task_bp.route('/tasks', methods=['POST'])
def create_task():
    task = task_controller.create(request.get_json(silent=True))
    return jsonify(task.to_dict()), 201

# controllers/task_controller.py
def create(data):
    validated = validate_task_payload(data, require_title=True)   # levanta ValidationError
    user_id, category_id = validated.get('user_id'), validated.get('category_id')
    if user_id and not User.get(user_id):
        raise NotFoundError('Usuário não encontrado')
    if category_id and not Category.get(category_id):
        raise NotFoundError('Categoria não encontrada')
    return Task.create(**validated)

# models/task.py
@classmethod
def create(cls, **fields):
    task = cls(**fields)
    db.session.add(task)
    db.session.commit()
    return task
```

Regras: a rota extrai a entrada e devolve a saída; o controller decide; o model grava. Cálculos (descontos, taxas, estatísticas) vão para o controller ou para método do model, nunca ficam na rota.

---

## PB-05 Eliminar estado global

**Antes:**
```python
db_connection = None
def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect("loja.db", check_same_thread=False)
    return db_connection
```

**Depois (conexão por requisição + factory):**
```python
# database.py
import sqlite3
from flask import g, current_app

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DB_PATH"])
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_app(app):
    app.teardown_appcontext(close_db)
```
```python
# app.py
def create_app():
    app = Flask(__name__)
    app.config.from_object(Settings)
    database.init_app(app)
    register_routes(app)
    register_error_handlers(app)
    return app
```

**JavaScript:** nada de `let globalCache = {}` exportado e mutado. Se o cache é necessário, encapsule numa classe instanciada no composition root e injetada onde for usada; se ninguém lê o valor, remova.
```js
class MemoryCache {
  #store = new Map();
  set(key, value) { this.#store.set(key, value); }
  get(key) { return this.#store.get(key); }
}
```

Banco em memória no SQLite: uma conexão única criada no `database/connection.js` e passada aos models por injeção continua válida, porque cada conexão `:memory:` é um banco diferente. Só não pode ser uma variável global solta.

---

## PB-06 Injeção de dependência e composition root

**Antes:**
```js
class AppManager {
  constructor() { this.db = new sqlite3.Database(':memory:'); }   // cria a dependência dentro
}
```
```python
class NotificationService:
    def __init__(self):
        self.email_user = 'taskmanager@gmail.com'      # config dentro da classe
        self.email_password = 'senha123'
```

**Depois:**
```js
// src/models/userModel.js
class UserModel {
  constructor(db) { this.db = db; }
  findByEmail(email) { return this.db.get('SELECT id FROM users WHERE email = ?', [email]); }
}

// src/app.js  (composition root)
const db = await createConnection(config);
const userModel = new UserModel(db);
const checkoutController = new CheckoutController({ userModel, courseModel, paymentService });
app.use('/api', buildRoutes({ checkoutController, reportController, userController }));
```
```python
class NotificationService:
    def __init__(self, smtp_host, smtp_port, smtp_user, smtp_password):
        self.smtp_host, self.smtp_port = smtp_host, smtp_port
        self.smtp_user, self.smtp_password = smtp_user, smtp_password

notification_service = NotificationService(Settings.SMTP_HOST, Settings.SMTP_PORT,
                                           Settings.SMTP_USER, Settings.SMTP_PASSWORD)
```

Regras: dependências chegam pelo construtor ou parâmetro; só o entry point usa `new` para montar o grafo; controllers não importam o driver de banco.

---

## PB-07 Hash seguro de senha

**Antes:**
```python
self.password = hashlib.md5(pwd.encode()).hexdigest()
cursor.execute("SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'")
```
```js
function badCrypto(pwd) { let hash = ""; for (...) hash += Buffer.from(pwd).toString('base64').substring(0, 2); return hash.substring(0, 10); }
```

**Depois (Python):**
```python
from werkzeug.security import generate_password_hash, check_password_hash

def set_password(self, pwd):
    self.password = generate_password_hash(pwd)

def check_password(self, pwd):
    return check_password_hash(self.password, pwd)
```
Login: busque o usuário **só pelo e-mail** (query parametrizada) e verifique o hash em código, não no SQL.

**Depois (Node, sem dependência nova):**
```js
const crypto = require('crypto');
const { promisify } = require('util');
const scrypt = promisify(crypto.scrypt);

async function hashPassword(password) {
  const salt = crypto.randomBytes(16).toString('hex');
  const key = await scrypt(password, salt, 64);
  return `${salt}:${key.toString('hex')}`;
}
async function verifyPassword(password, stored) {
  const [salt, hash] = stored.split(':');
  const key = await scrypt(password, salt, 64);
  return crypto.timingSafeEqual(Buffer.from(hash, 'hex'), key);
}
```

Compatibilidade:
- Seeds e dados iniciais passam a ser gravados já com hash, mantendo as mesmas senhas de login.
- Se pode haver registros antigos em texto ou MD5, aceite o formato antigo no login e regrave com o hash novo na hora (upgrade transparente). Registre isso no resumo.
- A senha nunca volta em resposta (ver PB-08).
- Senha padrão tipo `"123456"` para usuário criado sem senha: se o fluxo exige senha, exija; se o contrato permite omitir, gere valor aleatório forte e registre a mudança.

---

## PB-08 Proteger endpoints perigosos e limpar dados sensíveis

**Antes:**
```python
@app.route("/admin/query", methods=["POST"])
def executar_query():
    cursor.execute(request.get_json().get("sql"))      # SQL arbitrário, sem auth
```
```python
return jsonify({"status": "ok", "secret_key": "minha-chave...", "db_path": "loja.db", "debug": True})
```
```js
console.log(`Processando cartão ${cc} na chave ${config.paymentGatewayKey}`);
```
```python
def to_dict(self): return {..., 'password': self.password, ...}
```

**Depois:**
```python
# middlewares/auth.py
def require_auth(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            raise UnauthorizedError("Token ausente")
        g.current_user = token_service.verify(header[7:])   # 401 se inválido ou expirado
        return view(*args, **kwargs)
    return wrapper

def require_admin(view):
    @require_auth
    @wraps(view)
    def wrapper(*args, **kwargs):
        if g.current_user["role"] != "admin":
            raise ForbiddenError("Acesso restrito a administradores")
        return view(*args, **kwargs)
    return wrapper
```
- Rota que executa SQL arbitrário recebido do cliente: **remova a execução livre**. Mantenha a rota respondendo (403/410 com mensagem) ou substitua por operação específica.
- Rotas destrutivas (`reset-db`): atrás do guarda acima, desligado por padrão.
- Health check: devolve só `status` e contagens. Nada de segredo, caminho de banco ou flag de debug.
- Serialização de usuário: remova `password`/`senha`/hash do `to_dict` e de qualquer `SELECT *` devolvido.
- Logs: nunca registrar cartão, senha, token ou chave. Se precisar, máscara (`**** **** **** 4444`).
- Debug e host vindos da config (PB-01), com default seguro.

### Autenticação real (AP-10)

Implemente autenticação de verdade, sem inventar mais do que o necessário e sem trocar de framework:

1. **Token assinado com expiração.** Dependência zero quando der: em Python/Flask use `itsdangerous` (já vem com o Flask) ou `hmac`; em Node use `crypto.createHmac`. O segredo vem da config (`SECRET_KEY`) e o prazo de `TOKEN_TTL_SECONDS`. O token carrega `user_id` e `role`.
2. **Login.** Se o projeto já tem login, ele passa a devolver o token real **no mesmo campo** que devolvia o falso (`token`), sem mudar o resto do corpo. Se não tem, crie um mínimo (`POST /auth/login` ou `/api/auth/login`) com e-mail e senha já existentes na tabela de usuários, e liste a rota nova em "Behavior Changes".
3. **Papel admin.** Use o campo de papel que já existe (`role`, `tipo`). Se não existe, defina o admin por `ADMIN_EMAIL` e `ADMIN_PASSWORD` do ambiente: o composition root garante esse usuário no boot, com a senha já em hash.
4. **Middleware.** `require_auth` lê `Authorization: Bearer <token>`, valida assinatura e expiração e coloca o usuário no contexto da requisição (401 se faltar ou for inválido). `require_admin` roda depois e exige papel admin (403).
5. **Política de rotas.** Públicas: login, cadastro, health, raiz e consultas de catálogo sem dado sensível, além do fluxo de entrada do negócio (por exemplo checkout que cria o aluno). Exigem login: todas as outras, e dados de um usuário só para ele mesmo ou para o admin. Exigem admin: relatórios financeiros e gerenciais, remover usuário, mudar `role`/`tipo`/`active`, criar usuário com papel diferente do padrão, rotas `/admin/...` e qualquer operação destrutiva.
6. **Troca do guarda antigo.** O `X-Admin-Key` do exemplo acima vira o `require_admin` por token. Remova `ADMIN_API_KEY` do código e do `.env.example`. Rotas destrutivas como `reset-db` continuam desligadas por padrão (`ADMIN_ENABLED`) além de exigirem admin.
7. **Documentação.** README e arquivos `.http` mostram como obter o token e como chamar rotas protegidas. A mudança vai inteira para "Behavior Changes" como correção de segurança.

Estrutura mínima: `services/token_service` (gerar e validar), `middlewares/auth` (`require_auth`, `require_admin`). Os controllers não conhecem o formato do token.

---

## PB-09 Eliminar N+1

**Antes:**
```python
for row in cursor.fetchall():                     # 1 query
    cursor2.execute("SELECT * FROM itens_pedido WHERE pedido_id = " + str(row["id"]))   # +N
    for item in cursor2.fetchall():
        cursor3.execute("SELECT nome FROM produtos WHERE id = " + str(item["produto_id"]))  # +N*M
```
```python
for t in tasks:
    user = User.query.get(t.user_id)
    cat = Category.query.get(t.category_id)
```

**Depois (SQL cru, 1 query com JOIN e agrupamento em memória):**
```python
rows = db.execute("""
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.produto_id, i.quantidade, i.preco_unitario, pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
""").fetchall()
pedidos = {}
for r in rows:
    pedido = pedidos.setdefault(r["id"], {... "itens": []})
    if r["produto_id"] is not None:
        pedido["itens"].append({"produto_id": r["produto_id"],
                                "produto_nome": r["produto_nome"] or "Desconhecido", ...})
return list(pedidos.values())
```

**Depois (ORM):**
```python
from sqlalchemy.orm import joinedload
tasks = Task.query.options(joinedload(Task.user), joinedload(Task.category)).all()

# contagens por grupo numa query só
counts = dict(db.session.query(Task.category_id, func.count(Task.id)).group_by(Task.category_id).all())
```

**JavaScript:** busque tudo com `JOIN` ou `WHERE id IN (...)` e monte o resultado em memória, em vez de `db.get` dentro de `forEach`.

Preserve a ordem e o formato do resultado original.

---

## PB-10 Transações e integridade

**Antes:**
```python
cursor.execute("INSERT INTO pedidos ...")
for item in itens:
    cursor.execute("INSERT INTO itens_pedido ...")
    cursor.execute("UPDATE produtos SET estoque = estoque - ...")
db.commit()      # falha no meio deixa dados pela metade
```
```js
this.db.run("DELETE FROM users WHERE id = ?", [id], () => res.send("Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco."));
```

**Depois (Python):**
```python
try:
    with db:                                    # commit ou rollback automático
        pedido_id = pedido_model.insert(db, usuario_id, total)
        for item in itens:
            updated = db.execute(
                "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                (item["quantidade"], item["produto_id"], item["quantidade"]))
            if updated.rowcount == 0:
                raise ValidationError("Estoque insuficiente")
            item_model.insert(db, pedido_id, item)
except sqlite3.Error:
    raise DatabaseError("Falha ao gravar o pedido")
```
O `UPDATE ... WHERE estoque >= ?` verifica e baixa o estoque no mesmo comando, o que evita a corrida entre "checar" e "atualizar".

**Depois (JavaScript):**
```js
async withTransaction(fn) {
  await this.run('BEGIN');
  try {
    const result = await fn();
    await this.run('COMMIT');
    return result;
  } catch (err) {
    await this.run('ROLLBACK');
    throw err;
  }
}

// remoção sem órfãos
await db.withTransaction(async () => {
  await db.run('DELETE FROM payments WHERE enrollment_id IN (SELECT id FROM enrollments WHERE user_id = ?)', [id]);
  await db.run('DELETE FROM enrollments WHERE user_id = ?', [id]);
  await db.run('DELETE FROM users WHERE id = ?', [id]);
});
```

Se o ORM cuida da sessão, use `db.session.commit()` uma única vez ao fim do caso de uso, com `rollback` no erro, e `cascade="all, delete-orphan"` no relacionamento em vez de apagar filhos num loop.

Remoção que antes deixava órfãos é **mudança de comportamento**: registre.

---

## PB-11 Callbacks para async/await

**Antes:**
```js
this.db.get("SELECT * FROM courses WHERE id = ?", [cid], (err, course) => {
  if (err || !course) return res.status(404).send("Curso não encontrado");
  this.db.get("SELECT id FROM users WHERE email = ?", [e], (err, user) => {
    ...
      this.db.run("INSERT INTO enrollments ...", [userId, cid], function (err) {
        ... self.db.run("INSERT INTO payments ...", ..., function (err) { ... });
```
```js
let pending = courses.length;
courses.forEach(c => db.all(..., () => { pending--; if (pending === 0) res.json(report); }));
```

**Depois:**
```js
// database/connection.js  (wrapper promisificado)
const run = (sql, params = []) => new Promise((resolve, reject) =>
  db.run(sql, params, function (err) { err ? reject(err) : resolve({ lastID: this.lastID, changes: this.changes }); }));
const get = (sql, params = []) => new Promise((resolve, reject) =>
  db.get(sql, params, (err, row) => (err ? reject(err) : resolve(row))));
const all = (sql, params = []) => new Promise((resolve, reject) =>
  db.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows))));

// controllers/checkoutController.js
async checkout(req, res) {
  const course = await this.courseModel.findActiveById(courseId);
  if (!course) throw new NotFoundError('Curso não encontrado');
  const user = await this.userModel.findByEmail(email);
  ...
}

// relatório: consultas independentes em paralelo
const report = await Promise.all(courses.map(async (c) => { ... }));
```

Handlers `async` precisam de um wrapper que encaminhe a rejeição ao middleware de erro (veja PB-12), senão Express 4 deixa a requisição pendurada:
```js
const asyncHandler = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);
```

---

## PB-12 Tratamento de erro centralizado e validação

**Antes (repetido em todo handler):**
```python
def listar_produtos():
    try:
        ...
    except Exception as e:
        print("ERRO: " + str(e))
        return jsonify({"erro": str(e)}), 500
```

**Depois (Python):** as exceções ficam num módulo próprio (`errors.py`), para models e controllers poderem levantá-las sem importar a camada de middleware.
```python
# errors.py
class AppError(Exception):
    status_code = 500
    def __init__(self, message, include_success=False):
        super().__init__(message)
        self.message = message
        self.include_success = include_success   # só alguns erros do original traziam "sucesso": false

    def to_body(self):
        body = {"erro": self.message}
        if self.include_success:
            body["sucesso"] = False
        return body

class ValidationError(AppError): status_code = 400
class NotFoundError(AppError):   status_code = 404
class ConflictError(AppError):   status_code = 409
class ForbiddenError(AppError):  status_code = 403
```
```python
# middlewares/error_handler.py
from werkzeug.exceptions import HTTPException

def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return jsonify(err.to_body()), err.status_code        # mantém o formato original de cada erro

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        if isinstance(err, HTTPException):                     # 404/405 do próprio Flask seguem como estavam
            return err
        app.logger.exception("Erro não tratado")
        return jsonify({"erro": "Erro interno do servidor"}), 500
```
Controllers e models levantam `NotFoundError("Produto não encontrado")` em vez de montar `jsonify`. Sem o `isinstance(err, HTTPException)`, o handler de `Exception` transforma 404 e 405 em 500.

**Depois (Express):**
```js
// middlewares/errorHandler.js
function errorHandler(err, req, res, next) {
  const status = err.statusCode || 500;
  if (status === 500) console.error(err);
  res.status(status).send(status === 500 ? 'Erro interno' : err.message);   // mantenha o formato original (texto ou JSON)
}
app.use(errorHandler);    // depois das rotas
```

Validação: crie um validador por recurso e use em criar **e** atualizar:
```python
def validate_product(data, partial=False):
    if not isinstance(data, dict):
        raise ValidationError("Dados inválidos")
    ...
```
Troque `except:` sem tipo por exceções específicas (`ValueError`, `TypeError`, `SQLAlchemyError`) e converta tipos com tratamento (`int(x)` dentro de try que levanta `ValidationError`).

Preserve as mensagens e os códigos de status que o app já devolvia para cada erro de domínio.

---

## PB-13 Remover duplicação

**Antes (a mesma regra em 5 lugares):**
```python
if t.due_date:
    if t.due_date < datetime.utcnow():
        if t.status != 'done' and t.status != 'cancelled':
            task_data['overdue'] = True
        else: ...
```
```python
result.append({"id": row["id"], "nome": row["nome"], "descricao": row["descricao"], ...})   # copiado em 4 funções
```

**Depois:**
```python
# models/task.py
def is_overdue(self):
    return bool(self.due_date and self.due_date < utcnow()
                and self.status not in ('done', 'cancelled'))

def to_dict(self, with_overdue=False):
    data = {...}
    if with_overdue:
        data['overdue'] = self.is_overdue()
    return data
```
```python
# models/produto_model.py
def _row_to_dict(row):
    return {k: row[k] for k in ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")}
```

Constantes repetidas (`VALID_STATUSES`) ficam num lugar só e são importadas. Se já existe um helper pronto e não usado (`process_task_data`, `calculate_percentage`), use-o em vez de criar outro, ou apague o que sobrar. Cuide para a deduplicação não mudar a saída.

---

## PB-14 Trocar APIs deprecated

| Antes | Depois |
|---|---|
| `datetime.utcnow()` | `datetime.now(timezone.utc)` |
| `Model.query.get(id)` | `db.session.get(Model, id)` |
| `@app.before_first_request` | inicializar na factory / `with app.app_context():` |
| `new Buffer(str)` | `Buffer.from(str)` |
| `req.param('x')` | `req.params.x` / `req.query.x` / `req.body.x` |
| `res.send(404)` | `res.sendStatus(404)` ou `res.status(404).send(msg)` |
| `body-parser` | `express.json()` |
| `fs.exists(p, cb)` | `fs.existsSync(p)` / `fs.promises.access(p)` |

**Atenção a `datetime.utcnow()`:** o substituto devolve datetime *com fuso*, e colunas SQLite/SQLAlchemy `DateTime` sem fuso guardam e devolvem datetime *sem fuso*. Comparar os dois lança `TypeError`. Crie um helper único e use-o em todo lugar:
```python
# utils/time.py
from datetime import datetime, timezone

def utcnow():
    """UTC atual sem tzinfo, compatível com colunas DateTime ingênuas."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
```
```python
created_at = db.Column(db.DateTime, default=utcnow)
updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
```

`Query.get`:
```python
# antes
user = User.query.get(user_id)
# depois
user = db.session.get(User, user_id)
```

Depois de trocar, suba a aplicação e confirme que o aviso de depreciação sumiu.

---

## PB-15 Constantes no lugar de magic values

**Antes:**
```python
if faturamento > 10000:
    desconto = faturamento * 0.1
elif faturamento > 5000:
    desconto = faturamento * 0.05
elif faturamento > 1000:
    desconto = faturamento * 0.02
if novo_status not in ["pendente", "aprovado", "enviado", "entregue", "cancelado"]:
```
```js
let status = cc.startsWith("4") ? "PAID" : "DENIED";
```

**Depois:**
```python
# config/constants.py
DESCONTO_POR_FAIXA = [(10000, 0.10), (5000, 0.05), (1000, 0.02)]   # (faturamento acima de, percentual)
STATUS_PEDIDO = ("pendente", "aprovado", "enviado", "entregue", "cancelado")

def calcular_desconto(faturamento):
    for limite, percentual in DESCONTO_POR_FAIXA:
        if faturamento > limite:
            return faturamento * percentual
    return 0
```
```js
const PAYMENT_STATUS = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });
const APPROVED_CARD_PREFIX = '4';
```

Constante com significado de negócio ganha nome e mora no módulo da camada que a usa (ou em `constants`). Não crie constante para valores que aparecem uma vez e já são autoexplicativos.

---

## PB-16 Nomes, código morto e logging

**Nomes (só variáveis e funções internas, nunca campos do contrato):**
```js
// antes
let u = req.body.usr; let e = req.body.eml; let p = req.body.pwd; let cid = req.body.c_id; let cc = req.body.card;
// depois
const { usr: name, eml: email, pwd: password, c_id: courseId, card: cardNumber } = req.body;
```
O JSON de entrada continua com `usr`, `eml`, `pwd`, `c_id`, `card`.

**Código morto:** apague imports sem uso, funções sem referência, variáveis só escritas, código comentado e dependências do manifesto que nada importa. Antes de apagar, busque a referência no projeto inteiro (inclusive testes e scripts como `seed.py`).

**Logging:**
```python
# antes
print("ERRO: " + str(e))
# depois
import logging
logger = logging.getLogger(__name__)
logger.error("Falha ao listar produtos", exc_info=True)
```
```js
// antes
console.log(`[LOG] Salvando no cache: ${key}`);
// depois: console.* só no entry point e no error handler, ou um logger simples injetado
```
Notificações que hoje são `print("ENVIANDO EMAIL...")` ficam atrás de uma função de notificação (service) para trocar a implementação depois.

**Condicionais:**
```python
# antes
if self.role == 'admin':
    return True
else:
    return False
# depois
return self.role == 'admin'
```
