================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1, SQLite)
Files:   15 analyzed | ~1158 lines of code

## Summary
CRITICAL: 4 | HIGH: 3 | MEDIUM: 6 | LOW: 4

## Findings

### [CRITICAL] Credenciais e segredos hardcoded (AP-01)
File: app.py:13, services/notification_service.py:9-10
Description: `app.config['SECRET_KEY'] = 'super-secret-key-123'` em app.py:13. Em `NotificationService.__init__`, `email_user = 'taskmanager@gmail.com'` e `email_password = 'senha123'` ficam escritos no código (notification_service.py:9-10).
Impact: Quem lê o repositório tem a secret key do Flask e a senha SMTP. Trocar qualquer um exige novo deploy.
Recommendation: Mover para um módulo de config que lê variáveis de ambiente (`SECRET_KEY`, `SMTP_*`) e criar `.env.example` (PB-01).

### [CRITICAL] God Class / God File (AP-03)
File: routes/report_routes.py:12-223
Description: `report_routes.py` mistura dois domínios no mesmo blueprint (`report_bp`): relatórios (`summary_report`, `user_report`) e o CRUD completo de categorias (`/categories`, linhas 157-223). Declara rotas, executa queries (`Task.query`, `User.query`), calcula estatísticas e formata JSON. `summary_report` (12-101) tem ~90 linhas com loops e `if` aninhados em 3-4 níveis.
Impact: Não dá para testar relatório ou categoria isoladamente, e qualquer mudança em categorias passa pelo arquivo de relatórios.
Recommendation: Separar em controller/service de relatórios e controller/model de categorias, com a rota só mapeando URL (PB-03).

### [CRITICAL] Senha armazenada ou comparada de forma insegura (AP-04)
File: models/user.py:29, 32; seed.py:19, 26, 33
Description: `set_password` e `check_password` usam `hashlib.md5(...)` sem salt. O seed grava usuários com senhas fracas: `'1234'`, `'abcd'`, `'pass'`. A regra de tamanho mínimo é 4 caracteres (user_routes.py:64, 115).
Impact: Um vazamento do `tasks.db` expõe todas as senhas, porque MD5 sem salt é revertido em segundos.
Recommendation: Usar `werkzeug.security.generate_password_hash`/`check_password_hash` e manter aceitação do hash MD5 antigo para os dados existentes (PB-07).

### [CRITICAL] Endpoints perigosos e vazamento de dados sensíveis (AP-05)
File: models/user.py:21; routes/user_routes.py:33, 85-86, 129, 209; app.py:34
Description: `User.to_dict()` inclui o campo `'password'` (o hash) e é devolvido por `GET /users/<id>` (user_routes.py:33), `POST /users` (85-86), `PUT /users/<id>` (129) e `POST /login` (209). `app.run(debug=True, host='0.0.0.0', port=5000)` está fixo em app.py:34.
Impact: O hash MD5 da senha sai em respostas da API, e o debugger do Werkzeug fica exposto em todas as interfaces de rede.
Recommendation: Remover `password` do `to_dict` e tornar debug/host configuráveis por ambiente, com debug desligado por padrão (PB-08).

### [HIGH] Regra de negócio dentro de controller ou rota (AP-06)
File: routes/task_routes.py:11-63, 85-154, 156-223, 240-271, 273-299; routes/user_routes.py:10-25, 42-90, 92-132, 134-151, 153-183; routes/report_routes.py:12-101, 103-155, 157-165, 167-188
Description: Os handlers acessam `Task.query`, `User.query`, `Category.query` e `db.session` diretamente, validam, calculam atraso (`overdue`), taxa de conclusão (`completion_rate`), estatísticas por usuário e orquestram várias entidades (ex.: `delete_user` apaga as tasks do usuário em loop, user_routes.py:140-142). Não existe camada de controller nem de service.
Impact: As regras só podem ser exercitadas subindo HTTP e não são reutilizáveis entre rotas.
Recommendation: Extrair o fluxo para controllers, regras para services e consultas para models, deixando as rotas só com o mapeamento (PB-04).

### [HIGH] Acoplamento forte sem injeção de dependência (AP-08)
File: routes/task_routes.py:2-5; routes/user_routes.py:2-4; routes/report_routes.py:2-5; app.py:9-31; seed.py:2
Description: As rotas importam `db` e os models concretos diretamente. `app.py` cria o `Flask`, a config, o banco e as tabelas (`db.create_all()`) em escopo de módulo, sem factory, e `seed.py` importa `app` desse módulo. Não há composition root.
Impact: Não dá para criar uma app com outra configuração (por exemplo, banco de teste) sem editar código, e os handlers não aceitam dependências mockadas.
Recommendation: Criar `create_app()` como composition root, ligando config, extensões, rotas e tratamento de erro num único lugar (PB-06).

### [HIGH] Autenticação ou autorização ausente ou simulada (AP-10)
File: routes/user_routes.py:119-125, 134-151, 210; routes/task_routes.py:11-299; routes/report_routes.py:12-223
Description: O login devolve `'token': 'fake-jwt-token-' + str(user.id)` (user_routes.py:210), previsível e nunca validado. Nenhuma rota confere identidade: qualquer cliente executa `DELETE /users/<id>`, altera `role`/`active` em `PUT /users/<id>` (119-125) e lê `/reports/*`. `User.is_admin()` existe, mas nenhuma rota o chama.
Impact: Qualquer pessoa promove a si mesma a admin ou apaga usuários e suas tasks.
Recommendation: Aplicar o guarda mínimo do PB-08 com middleware (PB-12) nas rotas administrativas e registrar a autenticação completa como recomendação, sem inventar sistema de login novo (PB-08, PB-12).

### [MEDIUM] Query N+1 (AP-12)
File: routes/task_routes.py:42, 51; routes/user_routes.py:22; routes/report_routes.py:56, 163
Description: `get_tasks` chama `User.query.get(t.user_id)` e `Category.query.get(t.category_id)` para cada task (task_routes.py:42, 51). `get_users` acessa `len(u.tasks)` (lazy) por usuário (user_routes.py:22). `summary_report` roda `Task.query.filter_by(user_id=u.id).all()` por usuário (report_routes.py:56), e `get_categories` roda um `count()` por categoria (report_routes.py:163).
Impact: O número de queries cresce linearmente com tasks, usuários e categorias (1+N, ou 1+2N em `/tasks`).
Recommendation: Usar eager loading (`joinedload`/`selectinload`) e agregações `GROUP BY` (PB-09).

### [MEDIUM] Lógica duplicada (AP-13)
File: routes/task_routes.py:17-28, 30-39, 71-80, 110, 177, 283-287; routes/user_routes.py:61, 106, 162-180; routes/report_routes.py:34-43, 132-135; models/task.py:23-36, 39, 50-60; utils/helpers.py:21, 57-108, 75, 110
Description: A regra "task atrasada" está copiada em 6 pontos (task_routes.py:30-39, 71-80, 283-287; user_routes.py:171-180; report_routes.py:34-43, 132-135), embora `Task.is_overdue()` já exista (models/task.py:50-60). A serialização campo a campo de task é repetida (task_routes.py:17-28, user_routes.py:162-169) apesar do `Task.to_dict`. A lista de status válidos aparece em task_routes.py:110, 177, models/task.py:39 e helpers.py:75, 110. A regex de e-mail aparece em user_routes.py:61, 106 e helpers.py:21. `process_task_data` (helpers.py:57-108) é um validador pronto que as rotas ignoram.
Impact: Corrigir uma regra em um ponto esquece os outros, e o comportamento diverge entre endpoints.
Recommendation: Centralizar o cálculo em `Task.is_overdue`, usar `to_dict` e constantes e validadores únicos (PB-13).

### [MEDIUM] Validação ausente ou inconsistente, erros engolidos (AP-14)
File: routes/task_routes.py:62, 96, 113, 137, 167, 182, 204, 236, 261, 264; routes/user_routes.py:102-103, 115, 124-125, 130, 149; routes/report_routes.py:186, 196-197, 207, 221; utils/helpers.py:46, 49, 88
Description: Há 12 `except:` sem tipo (task_routes.py:62, 137, 204, 236; user_routes.py:130, 149; report_routes.py:186, 207, 221; helpers.py:46, 49, 88). `priority < 1` e `len(title)` assumem tipos corretos (task_routes.py:96, 113, 167, 182), e um valor string gera `TypeError` → 500. `int(priority)` e `int(user_id)` em `/tasks/search` não tratam `ValueError` (task_routes.py:261, 264). `update_category` faz `'name' in data` sem checar se o corpo é nulo (report_routes.py:196-197). `update_user` não valida `name` nem `active` (user_routes.py:102-103, 124-125), e `update_task` valida menos que `create_task`.
Impact: Entrada inválida vira 500 ou grava dado incorreto, e falhas reais ficam escondidas por `except:`.
Recommendation: Validar tipo e presença em um único lugar, capturar exceções específicas e tratar `ValueError`/`TypeError` como 400 (PB-12, PB-13).

### [MEDIUM] API deprecated ou obsoleta: `datetime.utcnow()` (AP-15)
File: models/category.py:11; models/task.py:15, 16, 52; models/user.py:14; routes/task_routes.py:31, 72, 215, 285; routes/user_routes.py:172; routes/report_routes.py:35, 42, 45, 71, 133; services/notification_service.py:35; utils/helpers.py:38; seed.py:66, 67, 69, 70, 74
Description: `datetime.utcnow()` é usado como default de colunas, em comparações de atraso e em timestamps. Foi marcado como deprecated no Python 3.12 e devolve datetime ingênuo.
Impact: Gera `DeprecationWarning` no Python 3.12+ e vai quebrar numa remoção futura. Também produz datetimes sem fuso.
Recommendation: Trocar por uma função de "agora UTC" única, sem quebrar o formato `str(...)` já exposto no JSON (PB-14).

### [MEDIUM] API deprecated ou obsoleta: `Model.query.get()` (AP-15)
File: routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227; routes/user_routes.py:29, 94, 136, 155; routes/report_routes.py:105, 192, 213
Description: `Model.query.get(id)` é o método legado do SQLAlchemy 2.x, usado em 16 pontos de busca por chave primária.
Impact: Emite `LegacyAPIWarning` no SQLAlchemy 2.x e é candidato a remoção.
Recommendation: Substituir por `db.session.get(Model, id)` dentro dos models (PB-14).

### [MEDIUM] Tratamento de erro repetido em cada handler (AP-16)
File: routes/task_routes.py:13-63, 146-154, 217-223, 231-238; routes/user_routes.py:80-90, 127-132, 144-151; routes/report_routes.py:182-188, 204-209, 217-223
Description: 10 handlers repetem o `try/except` que faz `rollback` e devolve `jsonify({'error': ...}), 500`, com mensagens diferentes ('Erro interno', 'Erro ao criar task', 'Erro ao atualizar'...). `app.py` não registra nenhum `errorhandler`.
Impact: Respostas inconsistentes, e cada rota nova precisa copiar o bloco.
Recommendation: Criar exceções de domínio e `errorhandler` central que produz `{'error': ...}` (PB-12).

### [LOW] Magic numbers e magic strings (AP-17)
File: routes/task_routes.py:96, 99, 110, 113, 136, 167, 169, 177, 182, 203; routes/user_routes.py:64, 71, 115, 120; routes/report_routes.py:24-28, 45, 180; models/task.py:11, 12, 39, 46; models/category.py:10; app.py:34
Description: Os literais `3`/`200` (tamanho do título), `1`/`5` (prioridade), `4` (senha), `7` (dias), `'%Y-%m-%d'`, `'#000000'`, a porta `5000` e as listas `['pending', 'in_progress', 'done', 'cancelled']` e `['user', 'admin', 'manager']` estão espalhados. As constantes existem em helpers.py:110-116, mas ninguém as usa.
Impact: Mudar uma regra exige caçar literais em vários arquivos.
Recommendation: Centralizar em constantes e usá-las em validações e models (PB-15).

### [LOW] Nomes ruins (AP-18)
File: routes/task_routes.py:16; routes/user_routes.py:14, 37, 161; routes/report_routes.py:24-28, 33, 55, 161; models/category.py:14; models/task.py:45
Description: Variáveis de uma letra (`t`, `u`, `c`, `d`, `p`) e `p1`..`p5` para contagem por prioridade. `data` e `result` genéricos. O arquivo `report_routes.py` e o blueprint `report_bp` guardam também as rotas de categorias.
Impact: Dificulta a leitura e esconde que categorias vivem no módulo de relatórios.
Recommendation: Renomear variáveis internas e mover categorias para módulo próprio, sem mudar campos do JSON (PB-16).

### [LOW] Código morto e imports não usados (AP-19)
File: app.py:7; models/task.py:3, 38-48, 50-60; models/user.py:34-38; routes/task_routes.py:7; routes/user_routes.py:6; routes/report_routes.py:7-8; utils/helpers.py:3-7, 9-116; services/notification_service.py:1-48; requirements.txt:4-6
Description: `import os, sys, json` em app.py:7 sem uso, `json` em task.py:3, `json, os, sys, time` em task_routes.py:7, `hashlib, json` em user_routes.py:6, `format_date, calculate_percentage` e `json` em report_routes.py:7-8, e `os, json, sys, math, hashlib` em helpers.py:3-7. Funções sem nenhuma referência: `validate_status`, `validate_priority`, `is_overdue` (models/task.py), `is_admin` (models/user.py) e todo `utils/helpers.py` (exceto o que foi importado e não chamado). `NotificationService` nunca é importada. `marshmallow`, `requests` e `python-dotenv` estão no manifesto (requirements.txt:4-6) sem nenhum import.
Impact: Ruído e dependências desnecessárias, e passa a falsa impressão de que existe validação e notificação.
Recommendation: Remover o que não tem uso e aproveitar o que for útil (`is_overdue`, constantes) nas camadas novas (PB-16).

### [LOW] Logging improvisado e condicionais verbosas (AP-20)
File: routes/task_routes.py:149, 153, 219, 234; routes/user_routes.py:83, 89, 147; services/notification_service.py:21, 24; utils/helpers.py:39, 41; models/task.py:40-43, 46-48, 51-60; models/user.py:35-38
Description: `print(...)` no lugar de `logging` em 11 pontos. `validate_status`, `validate_priority`, `is_overdue` e `is_admin` usam `if ...: return True else: return False` com até 4 níveis de `if`.
Impact: Sem níveis nem formato de log, e o código diz em 10 linhas o que cabe numa expressão.
Recommendation: Usar o módulo `logging` e retornar a expressão booleana direto (PB-16).

## Deprecated APIs
- models/category.py:11, models/task.py:15, 16, 52, models/user.py:14, routes/task_routes.py:31, 72, 215, 285, routes/user_routes.py:172, routes/report_routes.py:35, 42, 45, 71, 133, services/notification_service.py:35, utils/helpers.py:38, seed.py:66, 67, 69, 70, 74: `datetime.utcnow()` -> `datetime.now(timezone.utc)`
- routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227; routes/user_routes.py:29, 94, 136, 155; routes/report_routes.py:105, 192, 213: `Model.query.get(id)` -> `db.session.get(Model, id)`
- models/user.py:29, 32: `hashlib.md5` para senha -> `werkzeug.security` (tratado no AP-04)
- Verificado e não encontrado: `before_first_request`, `flask.json.JSONEncoder`, `imp`, `distutils`, `os.popen`, `asyncio.get_event_loop`.

## Architecture Notes
O projeto está em "Camadas parciais": existem `models/`, `routes/`, `services/` e `utils/`, mas as rotas fazem o papel de controller, service e acesso a dados ao mesmo tempo. Faltam camadas de controllers, config e tratamento de erro centralizado. `services/` e `utils/` estão sem uso. A Fase 3 propõe: `config/` lido do ambiente, `create_app()` como composition root, `models/` com acesso a dados, `services/` com regras, `controllers/` com o fluxo, `routes/` finas e `errors` com handler central, mantendo as 22 rotas e o formato do JSON.

================================
Total: 17 findings
================================
