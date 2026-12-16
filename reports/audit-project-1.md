================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 6 | HIGH: 5 | MEDIUM: 4 | LOW: 4

## Findings

### [CRITICAL] Credenciais e segredos hardcoded (AP-01)
File: app.py:7; controllers.py:289
Description: `app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"` está escrito no código, e o mesmo valor é repetido como literal na resposta do `health_check`.
Impact: Quem lê o repositório conhece a chave; trocá-la exige alterar código e fazer novo deploy.
Recommendation: Ler a chave de variável de ambiente num módulo de config e criar `.env.example` (PB-01).

### [CRITICAL] SQL Injection (AP-02)
File: models.py:28, 48-49, 58-60, 68, 92, 110, 127-128, 140, 149-150, 155, 158-160, 164-165, 174, 188, 192, 220, 224, 280, 291, 293, 295, 297
Description: Todas as queries de `models.py` são montadas por concatenação com `str(id)`, nomes, e-mails, senhas, status e termos de busca (`get_produto_por_id`, `criar_produto`, `atualizar_produto`, `deletar_produto`, `login_usuario`, `criar_usuario`, `criar_pedido`, `atualizar_status_pedido`, `buscar_produtos` com `LIKE '%" + termo + "%'` e `query += ...`).
Impact: Um login com `' OR '1'='1` autentica sem senha; qualquer campo de texto permite ler, alterar ou apagar o banco.
Recommendation: Trocar por queries parametrizadas com `?` e montar filtros dinâmicos com lista de parâmetros (PB-02).

### [CRITICAL] God Class / God File (AP-03): app.py
File: app.py:32-78
Description: O entry point declara rotas, cria a aplicação, define as rotas administrativas `reset_database` e `executar_query` e executa SQL diretamente (`cursor.execute` nas linhas 51-54 e 69).
Impact: Rotas, acesso a dados e configuração no mesmo arquivo; impossível testar ou reutilizar em isolamento.
Recommendation: Deixar `app.py` só como composition root, mover rotas para a camada de routes e o acesso a dados para models (PB-03).

### [CRITICAL] God Class / God File (AP-03): models.py
File: models.py:1-314
Description: Um único arquivo concentra acesso a dados de produtos, usuários, pedidos e relatórios, serialização manual de entidades, regras de negócio (cálculo de total do pedido em 137-146, controle de estoque em 163-166, faixas de desconto em 256-262) e orquestração de várias tabelas.
Impact: Qualquer mudança em um domínio afeta o arquivo inteiro; regras de negócio não são testáveis sem banco.
Recommendation: Separar por domínio (produto, usuário, pedido, relatório) e mover regras de negócio para controllers/services (PB-03).

### [CRITICAL] Senha armazenada ou comparada de forma insegura (AP-04)
File: models.py:110, 127-128; database.py:75-79
Description: `criar_usuario` grava a senha recebida em texto puro, `login_usuario` compara `senha = '" + senha + "'` direto no SQL, e o seed insere `admin123`, `123456` e `senha123` em texto.
Impact: Vazamento do banco expõe todas as senhas imediatamente.
Recommendation: Aplicar hash com `werkzeug.security`, aceitando o formato antigo durante a transição e migrando o seed (PB-07).

### [CRITICAL] Endpoints perigosos e vazamento de dados sensíveis (AP-05)
File: app.py:8, 47-78, 88; controllers.py:12, 22, 62, 96, 109, 126, 134, 144, 165, 186, 220, 227, 235, 255, 262, 285-292; models.py:83, 99
Description: `POST /admin/reset-db` apaga todas as tabelas e `POST /admin/query` executa SQL arbitrário do corpo, ambos sem proteção. `GET /usuarios` e `GET /usuarios/<id>` devolvem o campo `senha` (models.py:83, 99). O `health_check` devolve `secret_key`, `db_path` e `debug`. `debug=True` fixo e `host="0.0.0.0"`. Todos os handlers devolvem `str(e)` ao cliente.
Impact: Qualquer cliente de rede apaga o banco, executa SQL e lê senhas e a chave secreta; o debugger do Flask exposto permite execução de código.
Recommendation: Proteger ou remover as rotas admin, remover campos sensíveis das respostas, ler debug/host do ambiente e mensagens genéricas de erro (PB-08).

### [HIGH] Regra de negócio dentro de controller ou rota (AP-06)
File: controllers.py:24-62, 188-220, 237-255, 264-292
Description: `criar_produto` define a lista de categorias válidas e os limites de nome (24-62); `criar_pedido` dispara notificações simuladas de e-mail/SMS/push (208-210); `atualizar_status_pedido` decide regras de status e notificações (242-250); `health_check` acessa o banco diretamente com `get_db()` e SQL (264-292).
Impact: Regras não reutilizáveis nem testáveis sem HTTP; controller conhece detalhes de banco.
Recommendation: Mover regras para camada de domínio/services e SQL para models (PB-04).

### [HIGH] Estado global mutável (AP-07)
File: database.py:4-5, 8-10
Description: `db_connection = None` é reatribuída via `global` em `get_db()`, que também cria schema e seed na primeira chamada; uma única conexão com `check_same_thread=False` é compartilhada entre todas as requisições.
Impact: Estado compartilhado entre requisições, risco de concorrência e testes dependentes de ordem.
Recommendation: Conexão por requisição (ou factory) e inicialização do schema separada (PB-05).

### [HIGH] Acoplamento forte sem injeção de dependência (AP-08)
File: app.py:3-4, 49, 66; controllers.py:2-3, 266; models.py:1
Description: `app.py`, `controllers.py` e `models.py` importam `get_db` diretamente; os controllers importam o módulo `models` e funções soltas; não existe composition root que monte as dependências.
Impact: Impossível trocar o banco ou mockar models em teste.
Recommendation: Controllers recebem models por construtor e `create_app` monta o grafo (PB-06).

### [HIGH] Escrita em várias etapas sem transação e sem integridade (AP-09)
File: models.py:65-70, 133-169; database.py:45-53
Description: `criar_pedido` verifica estoque (140-145) separado da baixa (163-166), sem rollback em exceção após o INSERT do pedido (148-152). `deletar_produto` (68) remove o produto sem tratar `itens_pedido`, que não declara chave estrangeira (database.py:45-53); a listagem trata o órfão como "Desconhecido" (models.py:196, 228).
Impact: Pedido sem itens ou estoque inconsistente em caso de falha; itens órfãos após remoção de produto.
Recommendation: Transação única com rollback em falha e checagem de integridade (PB-10).

### [HIGH] Autenticação ou autorização ausente ou simulada (AP-10)
File: app.py:47-78; controllers.py:167-186, 237-262
Description: Nenhuma rota valida identidade. O `login` retorna os dados do usuário sem token, `tipo` nunca é usado em checagens, e rotas admin, relatório de vendas e mudança de status de pedido ficam abertas.
Impact: Qualquer pessoa executa operações administrativas e vê dados financeiros.
Recommendation: Aplicar o guarda mínimo do PB-08 nas rotas admin e registrar o restante como recomendação, sem inventar sistema de login (PB-08, PB-12).

### [MEDIUM] Query N+1 (AP-12)
File: models.py:139-141, 154-156, 187-193, 219-225
Description: `get_pedidos_usuario` e `get_todos_pedidos` fazem uma query de itens por pedido (`cursor2`) e outra de produto por item (`cursor3`); `criar_pedido` consulta o produto dentro de dois loops separados.
Impact: Custo 1 + N + N*M consultas; cresce linearmente com o volume de pedidos.
Recommendation: Usar JOIN ou consulta em lote e agrupar em memória (PB-09).

### [MEDIUM] Lógica duplicada (AP-13)
File: models.py:12-21, 31-40, 79-86, 95-102, 178-199, 211-231, 304-313; controllers.py:26-50, 66-90
Description: A serialização de produto é copiada campo a campo em três funções, a de usuário em duas e a de pedido em duas (idênticas, exceto pelo filtro); a validação de criação e de atualização de produto é copiada.
Impact: Correção em um ponto esquece os outros; comportamento diverge (a atualização valida menos que a criação).
Recommendation: Extrair helpers de serialização e de validação compartilhados (PB-13).

### [MEDIUM] Validação ausente ou inconsistente, erros engolidos (AP-14)
File: controllers.py:43-46, 64-96, 118-121, 146-165, 169-171, 195-203, 239-245; app.py:61-62
Description: `login`, `atualizar_status_pedido` e `executar_query` chamam `dados.get(...)` sem checar se o corpo é nulo; `float(preco_min)` sem tratar `ValueError`; `preco < 0` com tipo não validado; `atualizar_produto` não valida tamanho do nome nem categoria; `criar_pedido` não valida a estrutura dos itens; `criar_usuario` não valida e-mail; `atualizar_status_pedido` não confere se o pedido existe.
Impact: Entradas inválidas geram 500 em vez de 400; dados incorretos gravados.
Recommendation: Validação central de entrada com respostas 400 consistentes (PB-12, PB-13).

### [MEDIUM] Tratamento de erro repetido em cada handler (AP-16)
File: controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218-220, 226-227, 234-235, 254-255, 261-262, 291-292; app.py:77-78
Description: 16 handlers repetem `try/except Exception as e` devolvendo `str(e)` com 500; não há `errorhandler`. Os formatos divergem: `/health` usa `status`/`detalhes`, os demais `erro`.
Impact: Respostas inconsistentes, vazamento de detalhes internos, manutenção cara.
Recommendation: Handler central de erros e exceções de domínio (PB-12).

### [LOW] Magic numbers e magic strings (AP-17)
File: controllers.py:47, 49, 52, 242, 285-288; models.py:257-262; database.py:5; app.py:88
Description: Lista de categorias, lista de status, limites de nome 2/200, faixas de desconto (`10000`, `5000`, `1000` com `0.1`, `0.05`, `0.02`), nome do banco `loja.db`, porta `5000` e versão/ambiente fixos soltos no código.
Impact: Regras de negócio escondidas em literais, difíceis de achar e alterar.
Recommendation: Extrair constantes nomeadas e configuração (PB-15).

### [LOW] Nomes ruins (AP-18)
File: models.py:24, 54, 65, 89, 187-191, 219-223; controllers.py:14, 64, 98, 136, 160
Description: `cursor2`/`cursor3` sem significado, `id` sombreando o builtin como parâmetro e variável, `prod` abreviado, e mistura de estilos (`get_todos_produtos` vs `criar_produto` vs `relatorio_vendas`).
Impact: Leitura mais difícil; risco de sombreamento do builtin `id`.
Recommendation: Renomear variáveis internas, sem alterar nomes do contrato JSON (PB-16).

### [LOW] Código morto e imports não usados (AP-19)
File: models.py:2; database.py:2
Description: `import sqlite3` em `models.py` e `import os` em `database.py` nunca são usados.
Impact: Ruído e dependências desnecessárias.
Recommendation: Remover imports sem uso (PB-16).

### [LOW] Logging improvisado e condicionais verbosas (AP-20)
File: controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250; app.py:56, 83-86; controllers.py:17-20, 139-142, 200
Description: `print` com concatenação no lugar de `logging`, incluindo notificações simuladas (`ENVIANDO EMAIL/SMS/PUSH`) e o e-mail do usuário em log; `if/else` com return nos dois ramos e `not itens or len(itens) == 0`.
Impact: Sem níveis nem formatação de log; informação pessoal em stdout.
Recommendation: Usar o módulo `logging` e simplificar condicionais (PB-16).

## Deprecated APIs
None found. Checked: `datetime.utcnow`, `Model.query.get` (SQLAlchemy não usado), `before_first_request`, `flask.json.JSONEncoder`, `imp`/`distutils`, `os.popen`, hash MD5/SHA1 de senha; nenhum aparece em `app.py`, `controllers.py`, `database.py` e `models.py`.

## Architecture Notes
Projeto com 4 arquivos planos, sem camadas reais: `app.py` mistura rotas e SQL administrativo, `controllers.py` mistura HTTP, regra de negócio e SQL no health check, `models.py` concentra todo o acesso a dados e `database.py` guarda a conexão global, schema e seed.
Faltam config, tratamento de erro central, services/validação e composition root.
Na Fase 3: `config.py` lido do ambiente, `models/`, `controllers/`, `routes/`, `middleware/` de erro, `create_app` como entry point e queries parametrizadas com transações.

================================
Total: 19 findings
================================
