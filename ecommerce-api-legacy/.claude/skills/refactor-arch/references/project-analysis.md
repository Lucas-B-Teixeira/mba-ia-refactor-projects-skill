# Análise de projeto (Fase 1)

Objetivo: descobrir o que o projeto é e como está organizado, só com evidência do próprio código.

## 1. O que ignorar

Nunca conte nem leia como código-fonte do projeto:

`node_modules/`, `venv/`, `.venv/`, `env/`, `__pycache__/`, `.git/`, `dist/`, `build/`, `target/`, `vendor/`, `.idea/`, `.vscode/`, `.claude/`, `reports/`, arquivos de lock (`package-lock.json`, `yarn.lock`, `poetry.lock`, `Pipfile.lock`), bancos (`*.db`, `*.sqlite`), binários, imagens e minificados.

Para listar só o que importa, prefira `git ls-files` quando houver repositório e filtre pelo diretório atual. Sem git, use Glob/busca de arquivos aplicando a lista acima.

## 2. Linguagem

Procure primeiro o manifesto, depois confirme pelas extensões.

| Evidência | Linguagem |
|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py`, `*.py` | Python |
| `package.json`, `*.js`, `*.mjs`, `*.cjs` | JavaScript (Node.js) |
| `tsconfig.json`, `*.ts` | TypeScript |
| `pom.xml`, `build.gradle`, `*.java` | Java |
| `*.kt` | Kotlin |
| `go.mod`, `*.go` | Go |
| `composer.json`, `*.php` | PHP |
| `Gemfile`, `*.rb` | Ruby |
| `*.csproj`, `*.cs` | C# |
| `Cargo.toml`, `*.rs` | Rust |

Versão: campo `engines`/`python_requires`/`<java.version>`/`go` no manifesto, arquivos `.python-version`, `.nvmrc`, `.tool-versions`, `Dockerfile`. Se não houver, informe "não declarada" e cite a versão do runtime instalado só se você a consultou.

Quando houver mais de uma linguagem, a principal é a que concentra a maior parte do código de aplicação.

## 3. Framework

Procure a dependência no manifesto e confirme pelo import/uso no código.

| Dependência / uso | Framework |
|---|---|
| `flask`, `from flask import`, `Flask(__name__)` | Flask |
| `fastapi`, `FastAPI()` | FastAPI |
| `django`, `manage.py`, `settings.py`, `urls.py` | Django |
| `express`, `require('express')`, `express()` | Express |
| `fastify` | Fastify |
| `koa` | Koa |
| `@nestjs/core`, decorators `@Controller` | NestJS |
| `spring-boot-starter-web`, `@RestController` | Spring Boot |
| `laravel/framework`, `artisan` | Laravel |
| `rails`, `config/routes.rb` | Ruby on Rails |
| `gin-gonic/gin`, `gorilla/mux`, `net/http` | Gin / Gorilla / stdlib (Go) |
| `Microsoft.AspNetCore` | ASP.NET Core |

A versão vem do manifesto (ex.: `flask==3.1.1`). Se estiver como faixa (`^4.18.2`), registre a faixa.

Registre também as extensões que mudam a arquitetura: `flask-cors`, `flask-sqlalchemy`, `marshmallow`, `cors`, `body-parser`, `passport`, `jsonwebtoken`, etc.

## 4. Banco de dados

| Evidência | Banco / acesso |
|---|---|
| `import sqlite3`, `require('sqlite3')`, `better-sqlite3`, string `.db` | SQLite, SQL cru |
| `psycopg2`, `pg`, `postgresql://` | PostgreSQL |
| `pymysql`, `mysql2`, `mysql://` | MySQL |
| `pymongo`, `mongoose`, `mongodb://` | MongoDB |
| `flask_sqlalchemy`, `sqlalchemy`, `db.Model` | ORM SQLAlchemy |
| `sequelize`, `typeorm`, `prisma`, `knex` | ORM / query builder Node |
| `redis` | Redis (cache/fila) |

Para listar tabelas ou coleções:

1. `CREATE TABLE` no código, em migrations ou em scripts de seed
2. Classes que herdam de `db.Model`, `models.Model`, `Schema`, `@Entity`; o `__tablename__` ou o nome da classe
3. Strings SQL em `FROM`, `INSERT INTO`, `UPDATE`, `JOIN`

Anote se o banco é em memória, arquivo local ou servidor externo, e se há seed automático.

## 5. Domínio

Deduza o domínio de várias pistas juntas, nesta ordem de confiança:

1. Nomes das tabelas e entidades
2. Caminhos das rotas
3. README do projeto
4. Nomes de variáveis e mensagens de erro

Descreva em uma linha, com as entidades principais entre parênteses. Exemplo: "E-commerce API (produtos, pedidos, usuários)". Não descreva o que não consta no código.

## 6. Mapeamento da arquitetura atual

Responda, para o projeto inteiro, onde mora cada responsabilidade:

| Pergunta | Como descobrir |
|---|---|
| Onde está o entry point? | Arquivo com `app.run`, `app.listen`, `main()`, `if __name__ == "__main__"`, campo `main`/`scripts.start` |
| Onde as rotas são declaradas? | `@app.route`, `add_url_rule`, `Blueprint`, `router.get`, `app.post`, anotações de mapping |
| Onde está o SQL / acesso a dados? | `execute(`, `cursor`, `.query.`, `db.run`, `db.get`, `session.` |
| Onde ficam as regras de negócio? | Cálculos, condicionais de domínio, orquestração de várias entidades |
| Onde está a configuração? | Constantes de conexão, chaves, portas, `app.config`, `process.env`, `os.environ` |
| Existe tratamento de erro central? | `errorhandler`, `app.use((err, req, res, next)`, `ExceptionHandler` |
| Há injeção de dependência? | Dependências recebidas por construtor/parâmetro versus criadas ou importadas globalmente dentro do uso |

Classifique em uma das categorias:

| Classe | Sinais |
|---|---|
| **Monolítica sem camadas** | Poucos arquivos grandes; rotas, SQL e regra de negócio no mesmo arquivo ou numa única classe |
| **Camadas parciais** | Existem pastas como `models/`, `routes/`, `services/`, `utils/`, mas há regra de negócio e acesso a dados nas rotas, falta camada de controller ou de config |
| **MVC estruturado** | Rotas finas, controllers com o fluxo, models com dados, config separada, erro centralizado |

Descreva em uma frase como está o código hoje, citando os arquivos reais. Exemplo: "Monolítica: 4 arquivos, `models.py` mistura SQL, regra de negócio e formatação".

## 7. Contagem

- Arquivos de código: quantidade de arquivos fonte após aplicar a lista de ignorados (seção 1). Conte só linguagem de aplicação, não JSON de lock nem README.
- Linhas: soma das linhas dos arquivos contados. Use `wc -l` / `Measure-Object -Line` ou a numeração da leitura. Pode arredondar com `~`.

O número do relatório precisa bater com a realidade; confira de novo se parecer estranho.

## 8. Inventário de endpoints

Liste todos, com método, caminho, handler e arquivo. Formas de extrair:

| Framework | Onde olhar |
|---|---|
| Flask | `@app.route`, `@bp.route`, `app.add_url_rule`, `register_blueprint` (some prefixos) |
| FastAPI | `@app.get/post/...`, `APIRouter` |
| Django | `urlpatterns` |
| Express | `app.get/post/put/delete`, `router.*`, `app.use('/prefixo', router)` |
| Spring | `@GetMapping`, `@RequestMapping` |
| Laravel / Rails | `routes/*.php`, `config/routes.rb` |

Atenção a rotas registradas dentro de métodos, classes ou loops, e a converters de URL (`<int:id>`, `:id`).

## 9. Como a aplicação sobe

Descubra: comando (README, `scripts.start`, `app.run`), porta, variáveis de ambiente exigidas, passos prévios (instalar dependências, rodar seed) e se há migrations. Isso é necessário para a validação da Fase 3.

## 10. Verificações finais da Fase 1

- A linguagem e o framework vieram do manifesto e do código, não de suposição?
- O domínio condiz com as tabelas e rotas?
- O inventário de endpoints cobre todos os arquivos de rota?
- A contagem de arquivos exclui dependências e binários?
