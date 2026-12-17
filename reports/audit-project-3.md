================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python 3.12 + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1)
Files:   15 analyzed | ~1158 lines of code

## Summary
CRITICAL: 4 | HIGH: 3 | MEDIUM: 6 | LOW: 4

## Findings

### [CRITICAL] Credenciais e segredos hardcoded (AP-01)
File: app.py:13, services/notification_service.py:7-10
Description: `app.config['SECRET_KEY'] = 'super-secret-key-123'` em app.py:13. O construtor de `NotificationService` grava host/porta SMTP, usuário (`taskmanager@gmail.com`) e senha (`'senha123'`) como literais em notification_service.py:7-10.
Impact: Quem lê o repositório conhece a chave de sessão/assinatura e a senha da conta SMTP; trocar qualquer um exige novo deploy.
Recommendation: Mover para um módulo de config lido de variáveis de ambiente, com `.env.example` (PB-01).

### [CRITICAL] God Class / God File (AP-03)
File: routes/report_routes.py:12-101, 157-223; routes/task_routes.py:11-299
Description: report_routes.py mistura dois domínios no mesmo blueprint (`report_bp`): relatórios e o CRUD de categorias (linhas 157-223). `summary_report` (12-101, ~90 linhas) faz queries, cálculo de atrasos, estatísticas por usuário e formatação do JSON com ifs aninhados em 3 níveis. task_routes.py (299 linhas) declara rotas, executa queries ORM, valida entrada, serializa tasks à mão e calcula estatísticas.
Impact: Impossível testar regra, acesso a dados e HTTP em isolamento; qualquer mudança em relatórios ou tasks toca arquivos que fazem tudo.
Recommendation: Separar em routes finas, controllers, models com acesso a dados e módulos de serviço; mover categorias para o próprio controller (PB-03).

### [CRITICAL] Senha armazenada ou comparada de forma insegura (AP-04)
File: models/user.py:29, 32; seed.py:19, 26, 33
Description: `User.set_password` e `User.check_password` usam `hashlib.md5` sem salt. O seed grava senhas fracas (`'1234'`, `'abcd'`, `'pass'`).
Impact: Um vazamento do banco permite reverter todas as senhas em segundos; MD5 sem salt é vulnerável a rainbow tables.
Recommendation: Hash com salt via `werkzeug.security`, aceitando o formato legado só para validar o login e regravar (PB-07).

### [CRITICAL] Endpoints perigosos e vazamento de dados sensíveis (AP-05)
File: models/user.py:21; routes/user_routes.py:33, 85-86, 129, 209; app.py:34
Description: `User.to_dict()` inclui o campo `password` (hash MD5) e é devolvido por `get_user` (33), `create_user` (85-86), `update_user` (129) e `login` (209). app.py:34 sobe com `debug=True` e `host='0.0.0.0'` fixos.
Impact: Qualquer cliente recebe o hash da senha do usuário; o debugger do Werkzeug exposto em todas as interfaces permite execução remota de código.
Recommendation: Remover `password` da serialização e controlar debug/host por config (PB-08).

### [HIGH] Regra de negócio dentro de controller ou rota (AP-06)
File: routes/task_routes.py:11-63, 85-154, 156-223, 225-238, 240-271, 273-299; routes/user_routes.py:42-90, 92-132, 134-151, 153-183, 185-211; routes/report_routes.py:12-101, 103-155, 157-223
Description: Todos os handlers usam `Task.query`, `User.query`, `Category.query` e `db.session` diretamente, e calculam regras de domínio nas rotas: atraso (`due_date < utcnow` e status), taxas de conclusão, estatísticas por status/prioridade, validação de status/prioridade/role, cascata de remoção de tasks em `delete_user` (140-142). Vários handlers passam de 30 linhas (`create_task` 70, `update_task` 68, `summary_report` 90).
Impact: Regras não são reutilizáveis nem testáveis sem subir HTTP; a mesma regra fica copiada em várias rotas.
Recommendation: Extrair fluxo e regras para controllers e acesso a dados para models, deixando as rotas só com o mapeamento de URL (PB-04).

### [HIGH] Acoplamento forte sem injeção de dependência (AP-08)
File: app.py:9-31; seed.py:2; services/notification_service.py:5-10; routes/task_routes.py:2-5; routes/user_routes.py:2-4; routes/report_routes.py:2-5
Description: app.py cria `app`, configura, registra blueprints e executa `db.create_all()` na importação (30-31), sem factory nem composition root; seed.py:2 importa `app` do módulo de boot (o que dispara o `create_all`). As rotas importam `db` e os models concretos diretamente. `NotificationService` define configuração SMTP dentro do próprio construtor (5-10).
Impact: Não dá para criar a app com outra configuração (testes, banco em memória) nem trocar o serviço de e-mail; importar `app` tem efeito colateral no banco.
Recommendation: Criar `create_app()` como composition root, receber configuração e dependências por parâmetro (PB-06).

### [HIGH] Autenticação ou autorização ausente ou simulada (AP-10)
File: routes/user_routes.py:52, 71-72, 92-132, 134-151, 210; routes/task_routes.py:11, 65, 85, 156, 225, 240, 273; routes/user_routes.py:10, 27, 42, 153; routes/report_routes.py:12, 103, 157, 167, 190, 211
Description: `login` devolve o token fixo `'fake-jwt-token-' + str(user.id)` (210) e nenhuma rota valida token. Qualquer pessoa cria usuário com `role='admin'` (52, 71-72), altera `role`/`active` de qualquer usuário (119-125), apaga usuários (134-151), lê relatórios e altera categorias e tasks. O campo `role` nunca é checado.
Impact: Qualquer cliente anônimo executa operações administrativas e forja o "token" de qualquer usuário (basta somar o id).
Recommendation: Token assinado com expiração, middleware de autenticação e de papel admin, política de rotas públicas e protegidas (PB-08, PB-12).

### [MEDIUM] Query N+1 (AP-12)
File: routes/task_routes.py:42, 51; routes/user_routes.py:22; routes/report_routes.py:56, 163
Description: Em `get_tasks`, `User.query.get` (42) e `Category.query.get` (51) rodam dentro do loop das tasks. Em `get_users`, `len(u.tasks)` (22) dispara um lazy load por usuário. Em `summary_report`, `Task.query.filter_by(user_id=u.id)` (56) roda por usuário; em `get_categories`, `Task.query.filter_by(category_id=c.id).count()` (163) roda por categoria.
Impact: Custo 1+N (ou 1+2N) que cresce com o volume de tasks, usuários e categorias.
Recommendation: Carregar relacionamentos com joinedload/subqueryload e agregar contagens com `GROUP BY` numa só consulta (PB-09).

### [MEDIUM] Lógica duplicada (AP-13)
File: models/task.py:39, 50-60; routes/task_routes.py:17-39, 71-80, 110, 177, 283-287; routes/user_routes.py:15-23, 61, 71, 106, 120, 162-180; routes/report_routes.py:19-22, 34-43, 120-135; utils/helpers.py:21-23, 75, 110-111
Description: A regra "task atrasada" é reimplementada em task_routes.py (30-39, 71-80, 283-287), report_routes.py (34-43, 132-135) e user_routes.py (171-180), ignorando `Task.is_overdue` (task.py:50-60). A serialização de task é refeita campo a campo em task_routes.py:17-28 e user_routes.py:162-169 apesar de `Task.to_dict`. A lista de status válidos aparece em task_routes.py:110 e 177, models/task.py:39 e helpers.py:75, 110; a de roles em user_routes.py:71 e 120 e helpers.py:111; o regex de e-mail em user_routes.py:61 e 106 e helpers.py:21. Validação de criar/atualizar task é duplicada (task_routes.py:92-138 vs 166-205), enquanto `process_task_data` (helpers.py:57-108) fica sem uso.
Impact: Corrigir uma regra em um ponto esquece os demais e o comportamento diverge.
Recommendation: Centralizar em métodos do model, constantes e um validador único usado por criar e atualizar (PB-13).

### [MEDIUM] Validação ausente ou inconsistente, erros engolidos (AP-14)
File: routes/report_routes.py:186, 196-202, 207, 221; routes/task_routes.py:62, 96, 99, 113, 137, 167, 169, 182, 204, 236, 261, 264; routes/user_routes.py:102-103, 106, 115, 125, 130, 149; utils/helpers.py:46, 49, 88
Description: `except:` sem tipo em 12 pontos. `priority < 1` (113, 182) quebra com TypeError se o cliente enviar string; `len(title)` (96, 99, 167, 169) quebra se `title` não for string; `int(priority)` e `int(user_id)` em `search_tasks` (261, 264) lançam ValueError não tratado (500). `update_category` faz `'name' in data` (197) sem checar corpo vazio, e não valida nada que o `create_category` valida; `update_user` não valida `name` (102-103) nem `active` (125) e chama `re.match`/`len` em valores possivelmente não-string (106, 115).
Impact: Entrada inválida produz 500 genérico ou grava dados incorretos; falhas reais ficam escondidas pelos `except:`.
Recommendation: Validação única de entrada com tipos e respostas 400, exceções específicas e tratador central (PB-12, PB-13).

### [MEDIUM] API deprecated ou obsoleta: `datetime.utcnow()` (AP-15)
File: models/category.py:11; models/task.py:15, 16, 52; models/user.py:14; routes/report_routes.py:35, 42, 45, 71, 133; routes/task_routes.py:31, 72, 215, 285; routes/user_routes.py:172; services/notification_service.py:35; utils/helpers.py:38; seed.py:66, 67, 69, 70, 74
Description: `datetime.utcnow()` emite `DeprecationWarning` em Python 3.12 (confirmado ao rodar o app numa cópia descartável) e retorna datetime sem fuso.
Impact: Será removido em versão futura do Python; datas ingênuas em UTC são fonte de erros de comparação.
Recommendation: Usar `datetime.now(timezone.utc)` com helper único, mantendo o formato de saída (PB-14).

### [MEDIUM] API deprecated ou obsoleta: `Model.query.get()` (AP-15)
File: routes/report_routes.py:105, 192, 213; routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227; routes/user_routes.py:29, 94, 136, 155
Description: 16 chamadas a `Query.get()`, marcado como legado no SQLAlchemy 2.x (`LegacyAPIWarning` confirmado em runtime com SQLAlchemy 2.1.10).
Impact: Pode ser removido em upgrade do SQLAlchemy, quebrando todas as buscas por id.
Recommendation: Trocar por `db.session.get(Model, id)` (PB-14).

### [MEDIUM] Tratamento de erro repetido em cada handler (AP-16)
File: routes/report_routes.py:182-188, 204-209, 217-222; routes/task_routes.py:13-63, 146-154, 217-223, 231-238; routes/user_routes.py:80-90, 127-132, 144-151; app.py:9-34
Description: 10 handlers repetem `try/except` que faz rollback e devolve 500 com mensagem própria; alguns capturam `Exception as e` sem usar `e` (task_routes.py:221). app.py não registra nenhum `errorhandler`.
Impact: Respostas de erro inconsistentes, `print` como único registro e manutenção cara.
Recommendation: Exceções de domínio mais `errorhandler` central que produz o JSON `{'error': ...}` atual (PB-12).

### [LOW] Magic numbers e magic strings (AP-17)
File: app.py:34; routes/task_routes.py:96, 99, 104, 110, 113, 167, 169, 177, 182; routes/user_routes.py:64, 71, 115, 120; routes/report_routes.py:24-28, 45, 129, 180; services/notification_service.py:8
Description: Limites de título (3, 200), faixa de prioridade (1 a 5), prioridade padrão 3, tamanho mínimo de senha 4, listas inline de status e roles, janela de 7 dias (report_routes.py:45), limiar `priority <= 2` (129), cor padrão `'#000000'` (180), porta 5000 e porta SMTP 587 escritas direto no código.
Impact: Mudar uma regra exige caçar literais; os mesmos valores divergem entre arquivos.
Recommendation: Constantes nomeadas e config (PB-15).

### [LOW] Nomes ruins (AP-18)
File: routes/report_routes.py:24-28, 55, 59, 157-223; routes/task_routes.py:16, 51; routes/user_routes.py:14, 161; models/category.py:14; models/task.py:45-46; utils/helpers.py:83; seed.py:16, 23, 30, 39, 45, 51, 57, 78, 79
Description: Variáveis `p1`..`p5`, `u`, `t`, `d`, `p`, `cat`, `u1`..`u3`, `c1`..`c4`, `td`; `data` genérico em todos os handlers; as rotas de categorias vivem em `report_routes.py`/`report_bp`; `utils/helpers.py` guarda validação, constantes, logging e geração de id.
Impact: Leitura lenta e arquivos cujo nome não diz o que contêm.
Recommendation: Renomear variáveis internas (sem tocar nos campos do JSON) e reorganizar módulos por responsabilidade (PB-16).

### [LOW] Código morto e imports não usados (AP-19)
File: app.py:7; models/task.py:3, 38-48; models/user.py:34-38; routes/report_routes.py:7-8; routes/task_routes.py:7; routes/user_routes.py:6; services/notification_service.py:4-48; utils/helpers.py:3-7, 9-55, 57-108, 110-116; requirements.txt:4-6
Description: Imports sem uso: `os, sys, json` (app.py:7), `json` (task.py:3, report_routes.py:8), `format_date, calculate_percentage` (report_routes.py:7), `json, os, sys, time` (task_routes.py:7), `hashlib, json` (user_routes.py:6), `os, json, sys, math, hashlib` (helpers.py:3-7). Sem nenhuma referência: `Task.validate_status`/`validate_priority`, `User.is_admin`, a classe `NotificationService` inteira, todas as funções de helpers.py (incluindo `process_task_data`) e as constantes das linhas 110-116. `marshmallow`, `requests` e `python-dotenv` estão no requirements.txt e nenhum arquivo `.py` os importa.
Impact: Ruído, superfície de manutenção e dependências instaladas sem uso.
Recommendation: Remover ou ligar ao fluxo onde deveriam atuar (PB-16).

### [LOW] Logging improvisado e condicionais verbosas (AP-20)
File: routes/task_routes.py:149, 153, 219, 234; routes/user_routes.py:83, 89, 147; services/notification_service.py:21, 24; utils/helpers.py:39, 41; seed.py:93-96; models/task.py:40-43, 46-48, 50-60; models/user.py:35-38; utils/helpers.py:21-23, 53-55
Description: `print` no lugar de logging em rotas, serviço, helper e seed. Condicionais `if ...: return True else: return False` (task.py:40-43, 46-48; user.py:35-38; helpers.py:21-23, 53-55) e pirâmide de ifs em `is_overdue` (task.py:50-60) que cabem em uma expressão.
Impact: Sem níveis nem formato de log; código mais longo que o necessário.
Recommendation: Módulo `logging` e expressões booleanas diretas (PB-16).

## Deprecated APIs
- models/category.py:11, models/task.py:15, 16, 52, models/user.py:14, routes/report_routes.py:35, 42, 45, 71, 133, routes/task_routes.py:31, 72, 215, 285, routes/user_routes.py:172, services/notification_service.py:35, utils/helpers.py:38, seed.py:66, 67, 69, 70, 74: `datetime.utcnow()` -> `datetime.now(timezone.utc)`
- routes/report_routes.py:105, 192, 213; routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227; routes/user_routes.py:29, 94, 136, 155: `Model.query.get(id)` -> `db.session.get(Model, id)`

## Architecture Notes
Camadas parciais: existem `models/`, `routes/`, `services/` e `utils/`, mas falta a camada de controllers e um módulo de config; as rotas fazem acesso a dados, regra de negócio e serialização.
`app.py` cria a aplicação e executa `db.create_all()` na importação, sem factory; `seed.py` depende desse efeito colateral.
`services/notification_service.py` e `utils/helpers.py` não são usados por nenhum fluxo; o catálogo de validação já pronto em `helpers.py` é ignorado pelas rotas.
Não aplicável a esta stack: AP-02 (nenhuma query SQL montada por concatenação; o `like` em task_routes.py:252-253 usa bind do ORM), AP-07 (sem estado global mutável) e AP-11 (sem callbacks encadeados). AP-09 não foi registrado: `delete_user` apaga as tasks e o usuário num único commit (user_routes.py:140-146) e o `backref` anula `category_id` ao apagar categoria.
Na Fase 3: config por ambiente, `create_app()`, models com acesso a dados, controllers, routes finas, `errorhandler` central, hash de senha com salt, autenticação por token assinado com expiração e middleware de papel admin.

================================
Total: 17 findings
================================
