# Guidelines de arquitetura MVC (Fase 3)

Este é o alvo da refatoração. Vale para APIs HTTP (JSON), onde a "View" é a camada de rotas e de serialização da resposta.

## Camadas

| Camada | Responsabilidade | Pode depender de | Não pode |
|---|---|---|---|
| **Config** | Ler variáveis de ambiente, expor configuração tipada, defaults seguros | nada do projeto | Conter segredos reais, importar camadas de cima |
| **Models** | Estrutura dos dados, acesso ao banco (queries parametrizadas, transações), regras que pertencem à entidade (ex.: `is_overdue`, `hash de senha`), serialização da entidade | Config, conexão de banco | Conhecer HTTP (request, response, status code), chamar controllers |
| **Controllers** | Fluxo do caso de uso: validar entrada, chamar models, aplicar regras de negócio que cruzam entidades, decidir o resultado (sucesso ou erro de domínio), disparar notificações | Models, services externos | Escrever SQL, formatar HTTP além do mínimo, acessar o objeto de request do framework quando der para receber dados já extraídos |
| **Views / Routes** | Mapear método + URL para um método de controller, extrair dados da request, devolver a resposta JSON com o status certo | Controllers | Conter regra de negócio ou acesso a dados |
| **Middlewares / Errors** | Tratamento central de erro, autenticação/guardas, logging de requisição | Config | Conter regra de negócio |
| **Entry point (composition root)** | Criar a aplicação, montar as dependências, registrar rotas e middlewares, subir o servidor | Tudo | Ter lógica |

Regra de dependência: **Routes -> Controllers -> Models -> Config/DB**. Nunca no sentido contrário.

### Sobre services

MVC puro não tem camada de service. Aceite um módulo de `services/` só para integração externa ou para lógica compartilhada por vários controllers que não pertence a nenhuma entidade (envio de e-mail, notificação, cliente de gateway de pagamento). Se o projeto já tem `services/`, mantenha e corrija o que estiver errado dentro dele. Não crie service como cópia do controller.

## Estrutura alvo

### Python (Flask)

```
projeto/
├── app.py                      # entry point: chama create_app e sobe o servidor
├── config/
│   ├── settings.py             # configuração lida do ambiente
│   └── constants.py            # constantes de negócio (status, faixas, limites)
├── errors.py                   # exceções de domínio (AppError e filhas), importadas por models e controllers
├── database.py                 # conexão e criação de schema (sem estado global exposto)
├── models/
│   ├── produto_model.py        # um model por entidade
│   └── ...
├── controllers/
│   ├── produto_controller.py   # um controller por domínio
│   └── ...
├── views/                      # ou routes/
│   └── produto_routes.py       # Blueprints, só mapeamento
├── middlewares/
│   └── error_handler.py        # handlers de erro registrados no app
├── services/                   # só se houver integração externa
├── .env.example
└── requirements.txt
```

Use `create_app()` (application factory) e Blueprints. Conexão de banco por requisição via `flask.g` + `teardown_appcontext`, ou sessão do ORM.

Se o projeto usa ORM (SQLAlchemy), os models são as classes do ORM com métodos de consulta/negócio da entidade; não crie repositórios paralelos.

### Node.js (Express)

```
projeto/
├── src/
│   ├── app.js                  # composition root: monta e sobe
│   ├── config/
│   │   └── index.js            # lê process.env
│   ├── database/
│   │   └── connection.js       # abre o banco, schema, seed, helpers promisificados
│   ├── models/
│   │   ├── userModel.js
│   │   └── ...
│   ├── controllers/
│   │   ├── checkoutController.js
│   │   └── ...
│   ├── routes/
│   │   └── index.js            # só mapeia URL -> controller
│   ├── middlewares/
│   │   └── errorHandler.js
│   └── services/               # só integração externa
├── .env.example
└── package.json
```

Controllers e models são classes ou módulos que **recebem** suas dependências (`new CheckoutController({ userModel, courseModel })`), montadas no `app.js`.

### Outras stacks

Mantenha a mesma ideia com o idioma da stack: Spring (`@RestController` fino, `@Service` só quando necessário, `@Repository`), Laravel (`routes/`, `Http/Controllers`, `Models`), Django (`urls.py`, `views.py` finas, `models.py`), Go (`handlers`, `models`, `config`, `cmd/main.go`). Siga a convenção de nomes da própria stack.

## Regras por camada

### Models
- Toda query usa parâmetros. Nenhuma concatenação.
- Um model por entidade. Lista, busca por id, criação, atualização, remoção e consultas específicas ficam nele.
- Serialização (`to_dict`/`toJSON`) mora no model e **nunca** inclui senha, hash ou campos internos.
- Operações que tocam várias tabelas rodam numa transação.
- Não importa nada de HTTP.

### Controllers
- Funções ou métodos pequenos e legíveis. Cada um cobre um caso de uso.
- Validam entrada (existência do corpo, tipos, faixas) com um validador compartilhado, não com `if` espalhado.
- Erros de domínio viram exceções próprias (`NotFoundError`, `ValidationError`, `ConflictError`) tratadas no middleware de erro. O controller não monta resposta de erro manualmente.
- Quando o framework exige, devolvem o dado e o status; a rota serializa.

### Routes / Views
- Uma linha por rota: método, URL, handler do controller.
- Agrupe por recurso (Blueprint/Router).
- Sem lógica. Se precisar de `if`, ele pertence ao controller.

### Config
- Toda constante ambiental (porta, debug, caminho do banco, chaves, URLs, SMTP) vem daqui.
- Segredo lido do ambiente. Sem valor padrão real: use vazio, valor aleatório gerado no boot ou falhe de forma clara quando for indispensável.
- Entregue um `.env.example` com os nomes das variáveis e valores de exemplo inofensivos.

### Tratamento de erro
- Um único ponto traduz exceção em resposta HTTP, mantendo o formato de erro que o projeto já usa.
- Exceções inesperadas devolvem mensagem genérica ao cliente e vão para o log com detalhe.

### Entry point
- Cria a aplicação, lê a config, monta as dependências, registra middlewares e rotas, sobe o servidor. Sem regra de negócio.
- Subir o servidor só acontece sob guarda (`if __name__ == "__main__"`, `require.main === module`) para permitir importar a app em testes.

## Projeto que já tem camadas

Não refatore por refatorar. Avalie cada arquivo:

1. O que já está na camada certa fica.
2. Regra de negócio e acesso a dados dentro de rotas sobem/descem para controller e model.
3. Falta de controller: crie, movendo a lógica das rotas, e deixe as rotas finas.
4. Configuração espalhada: centralize.
5. Helpers e utils que viraram depósito: mova cada função para a camada que lhe pertence e apague o que ninguém usa.
6. Preserve nomes de módulos que já fazem sentido para não gerar diff desnecessário.

## Checklist da estrutura final

- [ ] Existe módulo de configuração e nada sensível está hardcoded
- [ ] Models abstraem os dados, sem HTTP
- [ ] Routes só mapeiam
- [ ] Controllers concentram o fluxo e as regras
- [ ] Tratamento de erro centralizado
- [ ] Entry point claro e sem lógica
- [ ] Nenhuma dependência de camada de cima para baixo invertida
- [ ] `.env.example` e README do projeto atualizados com o novo layout

## Autenticação e autorização

- **Token:** gerado e validado num service (`token_service`), com segredo e prazo vindos da config.
- **Middleware:** `middlewares/auth` com `require_auth` (identifica o usuário) e `require_admin` (exige papel admin). As rotas declaram qual usam; os controllers só leem o usuário do contexto da requisição.
- **Rotas públicas** ficam explícitas e curtas. O que não for público exige login.
- O formato do token e o segredo nunca aparecem em controllers, models ou respostas.
