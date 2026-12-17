================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python 3.12.10 + Flask 3.1.1 (flask-cors 5.0.1)
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 9 | HIGH: 5 | MEDIUM: 4 | LOW: 4

## Findings

### [CRITICAL] Credenciais e segredos hardcoded (AP-01)
File: app.py:7, controllers.py:289
Description: `app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"` está escrito em app.py, e o mesmo literal é repetido dentro da resposta do `health_check` em controllers.py.
Impact: Quem lê o repositório conhece a chave de assinatura; trocá-la exige alterar código e fazer novo deploy.
Recommendation: Ler a chave de variável de ambiente num módulo de config central, com `.env.example` (PB-01).

### [CRITICAL] SQL Injection (AP-02)
File: models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155, 157-161, 163-166, 174, 188, 192, 220, 224, 279-281, 291, 293, 295, 297
Description: Todas as queries são montadas por concatenação com `+` e `str(...)`: get_produto_por_id, criar_produto, atualizar_produto, deletar_produto, get_usuario_por_id, login_usuario (e-mail e senha no WHERE), criar_usuario, criar_pedido, get_pedidos_usuario, get_todos_pedidos, atualizar_status_pedido e buscar_produtos (LIKE e filtros por `query +=`).
Impact: `' OR '1'='1` no campo e-mail faz login sem senha; qualquer campo de texto (nome, categoria, termo de busca, status) permite ler, alterar ou destruir o banco.
Recommendation: Trocar tudo por queries parametrizadas com `?` e montar filtros dinâmicos com lista de parâmetros (PB-02).

### [CRITICAL] God Class / God File (AP-03): entry point
File: app.py:7-9, 11-30, 32-45, 47-78, 80-88
Description: app.py configura segredo e debug, registra 14 rotas, define o handler `index` e os endpoints `/admin/reset-db` e `/admin/query`, que executam SQL direto via `get_db()`, e ainda sobe o servidor. Rotas, acesso a dados e configuração estão no mesmo arquivo.
Impact: Não dá para testar rotas, config ou SQL em isolamento; qualquer mudança no boot afeta tudo.
Recommendation: Reduzir app.py a composition root (factory) e mover rotas, config e acesso a dados para suas camadas (PB-03).

### [CRITICAL] God Class / God File (AP-03): models
File: models.py:1-314
Description: models.py mistura SQL, serialização campo a campo, validação de estoque, cálculo de total do pedido e regra de desconto do relatório (256-262) para produtos, usuários, pedidos e relatórios num único módulo de funções.
Impact: Quatro domínios acoplados num arquivo de ~314 linhas; a regra de negócio só roda junto com o SQL.
Recommendation: Separar por entidade (models de acesso a dados) e extrair a regra de negócio para controllers/services (PB-03, PB-04).

### [CRITICAL] Senha armazenada ou comparada de forma insegura (AP-04)
File: database.py:75-79, models.py:109-111, 126-129, controllers.py:155-160
Description: As senhas são gravadas em texto puro (criar_usuario recebe `senha` e insere direto) e o seed grava "admin123", "123456" e "senha123". O login compara `senha = '...'` direto no SQL.
Impact: Vazamento do banco expõe todas as senhas; senhas fracas no seed.
Recommendation: Hash com `werkzeug.security`, seed já com hash, login lendo o hash e comparando com `check_password_hash`; aceitar o formato legado só para migrar no login (PB-07).

### [CRITICAL] Endpoints perigosos e vazamento de dados sensíveis (AP-05): endpoints admin
File: app.py:47-57, 59-78
Description: `/admin/reset-db` apaga itens_pedido, pedidos, produtos e usuarios, e `/admin/query` executa o SQL recebido no corpo (`cursor.execute(query)`), ambos sem nenhuma autenticação.
Impact: Qualquer pessoa na rede executa SQL arbitrário ou apaga o banco inteiro.
Recommendation: Exigir autenticação e papel admin, e remover a execução de SQL livre (PB-08).

### [CRITICAL] Endpoints perigosos e vazamento de dados sensíveis (AP-05): dados sensíveis em respostas
File: models.py:83, 99, controllers.py:130-132, 138-140, 285-289
Description: get_todos_usuarios e get_usuario_por_id devolvem o campo `senha`, e `/health` devolve `secret_key`, `db_path`, `debug` e `ambiente`.
Impact: Senhas e chave secreta saem em respostas HTTP abertas.
Recommendation: Remover `senha` da serialização e reduzir o health a status e contagens (PB-08).

### [CRITICAL] Endpoints perigosos e vazamento de dados sensíveis (AP-05): debug e bind aberto
File: app.py:8, 88
Description: `app.config["DEBUG"] = True` e `app.run(host="0.0.0.0", port=5000, debug=True)` fixos no código.
Impact: Debugger interativo do Werkzeug exposto em todas as interfaces.
Recommendation: Ler debug, host e porta do ambiente, com padrão seguro (PB-08, PB-01).

### [CRITICAL] Endpoints perigosos e vazamento de dados sensíveis (AP-05): exceções cruas ao cliente
File: app.py:78, controllers.py:12, 22, 62, 96, 109, 126, 134, 144, 165, 186, 220, 227, 235, 255, 262, 292
Description: Os handlers devolvem `str(e)` no corpo da resposta 500.
Impact: Mensagens internas de SQL e do Python chegam ao cliente.
Recommendation: Tratador central que devolve mensagem genérica e registra o detalhe em log (PB-08, PB-12).

### [HIGH] Regra de negócio dentro de controller ou rota (AP-06)
File: controllers.py:24-62, 64-96, 208-210, 242-250, 264-292
Description: criar_produto (39 linhas) e atualizar_produto (33 linhas) concentram validação e regra de categoria; criar_pedido dispara as "notificações" de e-mail, SMS e push; atualizar_status_pedido decide a lista de status e as notificações; health_check executa SQL direto com `get_db()`.
Impact: Regras não reutilizáveis nem testáveis sem HTTP, e o controller acessa o banco.
Recommendation: Mover validação e regras para camada de controller/service enxuta e o SQL do health para um model (PB-04).

### [HIGH] Estado global mutável (AP-07)
File: database.py:4-5, 8-12
Description: `db_connection = None` é reatribuída em `get_db()` via `global`, e uma única conexão SQLite (`check_same_thread=False`) é compartilhada por todas as requisições.
Impact: Estado compartilhado entre requisições e threads; testes dependem de ordem.
Recommendation: Conexão por requisição (ou factory) sem variável global (PB-05).

### [HIGH] Acoplamento forte sem injeção de dependência (AP-08)
File: app.py:4, 49, 66, 82, controllers.py:3, 266, models.py:1, 5, 25, 44, 55, 66, 73, 90, 106, 123, 134, 172, 204, 236, 276, 286, database.py:10
Description: models, controllers e app.py importam `get_db` e a chamam dentro de cada função; `sqlite3.connect` é chamado dentro de `get_db`; app.py registra funções do módulo `controllers` direto, sem composition root.
Impact: Impossível trocar o banco por um falso em testes.
Recommendation: Config e conexão criadas num ponto único e entregues às camadas (PB-06).

### [HIGH] Escrita em várias etapas sem transação e sem integridade (AP-09)
File: models.py:65-70, 133-169, 275-283, database.py:36-53
Description: criar_pedido checa estoque num loop (140-146) e só depois grava pedido, itens e baixa de estoque (148-166), sem tratamento de falha e sem bloqueio; qualquer exceção no meio deixa dados parciais sem rollback explícito. deletar_produto apaga o produto sem tratar itens_pedido, e as tabelas pedidos e itens_pedido não têm chave estrangeira (o código tolera produto inexistente com "Desconhecido" em 196 e 228). Cancelar pedido só atualiza o status (279-281) e não devolve o estoque, embora a mensagem em controllers.py:250 diga "Devolver estoque".
Impact: Pedido sem itens, estoque inconsistente, itens órfãos e estoque nunca devolvido no cancelamento.
Recommendation: Uma transação com rollback, checagem e baixa de estoque atômicas, FKs e tratamento dos filhos na remoção (PB-10).

### [HIGH] Autenticação ou autorização ausente ou simulada (AP-10)
File: app.py:11-30, 47, 59, controllers.py:167-186, database.py:32
Description: O login devolve os dados do usuário sem nenhum token e nenhuma rota valida identidade; relatórios financeiros, listagem de usuários, alteração de status de pedido e rotas admin estão abertas. A coluna `tipo` (admin/cliente) nunca é checada.
Impact: Qualquer pessoa executa operações administrativas.
Recommendation: Token assinado com expiração, middleware de autenticação e de papel admin, e política de rotas públicas e protegidas (PB-08, PB-12).

### [MEDIUM] Query N+1 (AP-12)
File: models.py:139-141, 154-155, 171-201 (cursores em 187-193), 203-233 (cursores em 219-225)
Description: get_pedidos_usuario e get_todos_pedidos fazem 1 query de pedidos, 1 de itens por pedido (`cursor2`) e 1 de produto por item (`cursor3`); criar_pedido consulta o produto de cada item em dois loops.
Impact: Custo 1 + N + N*M no número de pedidos e itens.
Recommendation: Um JOIN (ou queries em lote agrupadas) para pedidos, itens e nomes de produto (PB-09).

### [MEDIUM] Lógica duplicada (AP-13)
File: models.py:10-21, 31-40, 79-86, 95-102, 178-199, 211-231, 304-313, controllers.py:30-35, 74-79, 43-46, 87-90, 52-54, 242
Description: A serialização de produto é copiada em 3 funções e a de usuário em 2; o bloco inteiro de pedido com itens é duplicado entre get_pedidos_usuario e get_todos_pedidos; as validações de criar e atualizar produto são repetidas, e a lista de categorias e status vive escrita no meio de funções.
Impact: Correções esquecem uma das cópias, e criar e atualizar já divergem.
Recommendation: Uma função de serialização por entidade e validação compartilhada (PB-13).

### [MEDIUM] Validação ausente ou inconsistente, erros engolidos (AP-14)
File: controllers.py:43-46, 81-90, 118-121, 169-171, 195-203, 239-245, 224, app.py:61-62, models.py:139-146
Description: Comparações `preco < 0` e `estoque < 0` quebram com tipo errado; atualizar_produto valida menos que criar (sem tamanho do nome e sem categoria); `float(preco_min)` sem tratar ValueError; login, atualizar_status e `/admin/query` chamam `.get` sem checar se o corpo existe; criar_pedido não valida usuario_id existente, nem as chaves e a quantidade dos itens (KeyError e quantidade negativa); atualizar_status_pedido não checa se o pedido existe.
Impact: 500 para entrada inválida e dados incorretos gravados (ex.: quantidade negativa aumentando estoque).
Recommendation: Validação de entrada e de existência no controller, com erros 400/404 (PB-12, PB-13).

### [MEDIUM] Tratamento de erro repetido em cada handler (AP-16)
File: controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218-220, 226-227, 234-235, 254-255, 261-262, 291-292, app.py:77-78
Description: O mesmo `except Exception as e` que devolve 500 aparece em 16 handlers, sem `errorhandler`; o formato de erro varia (`{"erro"}`, `{"erro","sucesso"}`, `{"status","detalhes"}`).
Impact: Respostas inconsistentes e vazamento de detalhes internos.
Recommendation: Exceções de domínio e `errorhandler` central (PB-12).

### [LOW] Magic numbers e magic strings (AP-17)
File: models.py:150, 247, 250, 253, 256-262, 122, controllers.py:41, 47-50, 52, 242, 285-288, database.py:5, 32, app.py:88
Description: Faixas de desconto (10000/5000/1000 e 0.1/0.05/0.02), status 'pendente'/'aprovado'/'cancelado', tipo "cliente", limites de nome (2 e 200), listas de categorias e status, versão, ambiente e caminho do banco "loja.db" e porta 5000 fixos.
Impact: Valores de negócio espalhados e difíceis de alterar com segurança.
Recommendation: Constantes nomeadas e config (PB-15).

### [LOW] Nomes ruins (AP-18)
File: models.py:187-193, 219-225, 24, 54, 65, 89, controllers.py:14, 64, 98, 136, models.py:4, 24, 72, 89, 171, 203
Description: `cursor2`/`cursor3`/`prod`, parâmetro `id` que sombreia o builtin, e mistura de estilos nos models (`get_todos_produtos`/`get_produto_por_id` com prefixo em inglês ao lado de `criar_produto`/`deletar_produto`).
Impact: Leitura mais difícil e inconsistência de estilo na mesma camada.
Recommendation: Nomes descritivos e padrão único; os campos do JSON não mudam (PB-16).

### [LOW] Código morto e imports não usados (AP-19)
File: models.py:2, database.py:2
Description: `import sqlite3` em models.py e `import os` em database.py nunca são usados.
Impact: Ruído e falsa impressão de dependência.
Recommendation: Remover os imports (PB-16).

### [LOW] Logging improvisado e condicionais verbosas (AP-20)
File: app.py:56, 83-86, controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250, 200
Description: 18 chamadas `print` com concatenação de strings; "notificações" de e-mail, SMS e push só impressas (208-210, 248, 250); `not itens or len(itens) == 0` redundante em 200.
Impact: Sem níveis nem formato de log; e-mails de usuário impressos no log.
Recommendation: Módulo `logging` com formatação lazy e condicionais simplificadas (PB-16).

## Deprecated APIs
None found. Checked: `datetime.utcnow`, `Model.query.get`, `before_first_request`, `flask.json.JSONEncoder`, `imp`/`distutils`, `os.popen`, `hashlib.md5/sha1`; nenhum aparece em app.py, controllers.py, database.py ou models.py, e a execução dos endpoints de leitura com `python -W always` não emitiu `DeprecationWarning`.

## Architecture Notes
Hoje a classificação é "camadas parciais" fraca: há controllers.py e models.py, mas app.py concentra rotas, config e SQL admin, o controller tem regra e SQL, e models.py mistura SQL, regra e serialização. Faltam config, tratamento de erro central, autenticação, camada de rotas separada e composition root. Na Fase 3: config.py lido do ambiente, models por entidade com queries parametrizadas e transações, controllers enxutos, routes só com mapeamento, errorhandler central, autenticação por token assinado com papel admin, hash de senha e N+1 resolvido com JOIN.

================================
Total: 22 findings
================================
