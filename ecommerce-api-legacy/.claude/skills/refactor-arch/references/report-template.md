# Template do relatório de auditoria (Fase 2)

Use exatamente esta estrutura. O mesmo texto é impresso no terminal e salvo em `reports/<arquivo do relatório>`.

## Regras de preenchimento

- Cabeçalhos em inglês, conteúdo descritivo em português.
- Os findings ficam em ordem de severidade: todos os CRITICAL, depois HIGH, MEDIUM e LOW.
- Dentro da mesma severidade, ordene pelo ID do catálogo e depois pelo arquivo.
- `File:` sempre com caminho relativo ao projeto e linhas conferidas. Uma linha: `app.py:8`. Intervalo: `models.py:28-52`. Várias ocorrências no mesmo arquivo: `models.py:28, 48-50, 58-60`.
- Isso vale para **todos** os findings, inclusive AP-15 (API deprecated): o `File:` do finding lista cada arquivo e cada linha onde a API aparece. Nunca escreva "ver seção", "vários arquivos" ou "em todo o projeto". A seção `Deprecated APIs` repete os mesmos usos agrupados por API, com o substituto.
- `Description` diz o que existe naquele trecho, citando nomes reais (funções, variáveis, valores). Nada genérico.
- `Impact` explica a consequência concreta para este projeto.
- `Recommendation` aponta a ação e o padrão do playbook (`PB-xx`).
- A contagem do `Summary` precisa bater com os findings listados.
- Não use severidade que não esteja no catálogo para aquele anti-pattern, a menos que o contexto justifique claramente e você explique no `Description`.
- Se alguma severidade não tiver findings, mantenha a contagem em 0.

## Estrutura

````markdown
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome do diretório do projeto>
Stack:   <linguagem> + <framework>
Files:   <N> analyzed | ~<L> lines of code

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

## Findings

### [CRITICAL] <Nome do anti-pattern> (AP-xx)
File: <arquivo>:<linhas>
Description: <o que existe no código>
Impact: <consequência>
Recommendation: <ação> (PB-xx)

### [HIGH] <Nome do anti-pattern> (AP-xx)
File: <arquivo>:<linhas>
Description: ...
Impact: ...
Recommendation: ...

(... demais findings, MEDIUM e depois LOW ...)

## Deprecated APIs
<Lista "arquivo:linha: API usada -> substituto recomendado" para cada uso encontrado.
Se não houver nenhum, escreva: "None found. Checked: <o que foi verificado>".>

## Architecture Notes
<3 a 6 linhas sobre o estado geral: camadas existentes, camadas ausentes, o que será proposto na Fase 3.>

================================
Total: <N> findings
================================
````

Ao final do relatório impresso no terminal (e não no arquivo), peça a confirmação:

```
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

## Exemplo de finding bem escrito

```markdown
### [CRITICAL] SQL Injection (AP-02)
File: models.py:28, 48-50, 58-60, 110
Description: Queries montadas por concatenação de strings com dados do usuário em get_produto_por_id, criar_produto, atualizar_produto e login_usuario. O login compara a senha direto no SQL.
Impact: Um payload como `' OR '1'='1` autentica sem senha; qualquer campo de texto permite ler ou destruir o banco.
Recommendation: Trocar por queries parametrizadas e isolar o acesso a dados nos models (PB-02).
```

## Exemplo ruim (não faça)

```markdown
### [HIGH] Código ruim
File: models.py
Description: O código está mal organizado.
```

Falta ID do catálogo, linhas, descrição concreta, impacto e ação.
