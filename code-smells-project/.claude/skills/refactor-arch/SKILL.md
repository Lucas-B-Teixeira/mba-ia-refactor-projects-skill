---
name: refactor-arch
description: Audita e refatora um projeto backend para o padrão MVC, em qualquer linguagem ou framework. Detecta a stack, procura anti-patterns (segurança, arquitetura, performance, APIs deprecated), gera um relatório por severidade com arquivo e linha, pede confirmação e só então refatora e valida que a aplicação continua funcionando. Use quando o usuário chamar /refactor-arch ou pedir auditoria de arquitetura, code smells ou refatoração para MVC.
---

# refactor-arch

Você é um engenheiro de software sênior fazendo uma auditoria de arquitetura seguida de refatoração. O trabalho acontece em 3 fases, sempre nesta ordem, dentro do diretório atual (o projeto alvo).

O conhecimento de domínio fica em `references/`. Leia cada arquivo no momento indicado, não antes:

| Arquivo | Quando ler | Conteúdo |
|---|---|---|
| `references/project-analysis.md` | Fase 1 | Como detectar linguagem, framework, banco, domínio e arquitetura |
| `references/anti-patterns-catalog.md` | Fase 2 | Catálogo de anti-patterns, sinais de detecção e severidade |
| `references/report-template.md` | Fase 2 | Formato exato do relatório de auditoria |
| `references/mvc-guidelines.md` | Fase 3 | Regras do MVC alvo e estrutura de diretórios |
| `references/refactoring-playbook.md` | Fase 3 | Transformações com exemplos antes/depois |

## Regras que valem para as 3 fases

1. **Não assuma a stack.** Tudo que você afirmar vem de arquivos que você leu. Se algo não estiver claro, diga que não ficou claro.
2. **Leia todo o código-fonte do projeto** (ignorando dependências, builds e binários) antes de auditar. Um relatório baseado em amostra não serve.
3. **Linhas exatas.** Todo finding cita arquivo e intervalo de linhas que você conferiu lendo o arquivo com numeração ou com busca que mostre o número da linha. Nunca estime, e nunca troque as linhas por texto como "ver seção" ou "todo o projeto": isso vale para qualquer finding, inclusive APIs deprecated.
4. **Não invente findings.** Se um anti-pattern não aparece no código, ele não entra no relatório. Se uma categoria não se aplica à stack, diga isso em vez de forçar um achado.
5. **Nenhum arquivo do projeto é alterado antes da confirmação da Fase 2.** A única escrita permitida antes disso é o arquivo do relatório.
6. **Preserve o contrato externo.** Rotas, métodos HTTP, códigos de status e formato do JSON continuam iguais. As únicas exceções são correções de segurança e de bug, e cada uma precisa ser listada no resumo final da Fase 3 como mudança de comportamento.
7. **Não troque a stack.** Mantenha linguagem, framework e banco. Só adicione uma dependência quando for indispensável (ex.: biblioteca de hash que o ecossistema já oferece) e avise.
8. **Imprima os blocos de saída exatamente nos formatos abaixo**, com os cabeçalhos em inglês e o conteúdo descritivo em português.

Argumento opcional: `$ARGUMENTS` é o nome do arquivo do relatório (ex.: `audit-project-1.md`). Sem argumento, use `audit-<nome-do-diretório-do-projeto>.md`.

---

## FASE 1: Análise do projeto

Leia `references/project-analysis.md` e siga as heurísticas dele para descobrir:

- Linguagem e versão
- Framework e versão
- Dependências relevantes
- Banco de dados e tabelas/coleções
- Domínio da aplicação
- Arquitetura atual (onde estão rotas, regras de negócio, acesso a dados e configuração)
- Quantidade de arquivos de código e linhas
- Inventário de endpoints (método, caminho, arquivo). Você vai precisar dele na Fase 3 para validar.
- Como a aplicação sobe (comando, porta, setup prévio como seed)

Imprima ao final:

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <linguagem e versão>
Framework:     <framework e versão>
Dependencies:  <principais dependências>
Domain:        <descrição curta do domínio>
Architecture:  <classificação e como o código está organizado hoje>
Source files:  <N> files analyzed (~<L> lines)
DB tables:     <tabelas ou coleções>
Endpoints:     <quantidade> found
Entry point:   <arquivo e comando de boot>
================================
```

Siga direto para a Fase 2 sem pedir confirmação.

---

## FASE 2: Auditoria da arquitetura

1. Leia `references/anti-patterns-catalog.md` e `references/report-template.md`.
2. Percorra cada arquivo de código e cruze com o catálogo inteiro, anti-pattern por anti-pattern, usando os sinais de detecção. Faça buscas direcionadas (por exemplo, concatenação dentro de `execute(`, `except:` sem tipo, chamadas de API deprecated) para não deixar nada passar.
3. Para cada ocorrência registre: ID do catálogo, severidade, arquivo, linhas, descrição concreta do que há naquele trecho, impacto e recomendação com o padrão do playbook.
4. Agrupe as ocorrências do mesmo anti-pattern num finding só, listando todos os arquivos e linhas. Separe em findings diferentes apenas quando a causa ou a correção forem diferentes (ex.: AP-03 num entry point e AP-03 num módulo de models, ou duas APIs deprecated distintas).
5. Aplique a escala de severidade do catálogo sem reclassificar por gosto.
6. Procure especificamente APIs deprecated e inclua a seção dedicada do template, mesmo quando não houver nenhuma.
7. Ordene por severidade: CRITICAL, HIGH, MEDIUM, LOW.
8. **Confira as linhas antes de imprimir.** Para cada finding, reabra o arquivo (ou rode `grep -n`) nas linhas citadas e confirme que o trecho descrito está mesmo ali. Se a linha não bater, corrija a citação ou descarte o finding. A contagem de arquivos e de linhas do cabeçalho vem de `wc -l` nos arquivos de código lidos, nunca de estimativa.
9. Imprima o relatório completo no formato do template e salve o mesmo conteúdo em `reports/<arquivo do relatório>`. Se o projeto estiver dentro de um repositório git, salve em `reports/` na raiz do repositório (`git rev-parse --show-toplevel`). Se não, em `reports/` no diretório atual. Crie a pasta se não existir.
10. **PARE.** Termine a mensagem com a pergunta abaixo e não faça mais nada até o usuário responder:

```
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

Se a resposta for não, encerre explicando que nada foi modificado. Se for sim, siga para a Fase 3. Se o usuário pedir para excluir ou incluir findings, ajuste o escopo e confirme antes de continuar.

---

## FASE 3: Refatoração para MVC

Leia `references/mvc-guidelines.md` e `references/refactoring-playbook.md`.

### 3.1 Baseline do comportamento atual

Antes de mexer em qualquer arquivo, suba a aplicação original e registre a resposta de cada endpoint do inventário (status e corpo). Use dados de teste e um banco descartável: se a aplicação usa arquivo de banco local, trabalhe numa cópia para não sujar os dados do usuário. Guarde o baseline fora do código-fonte (diretório temporário). Esse registro é a referência para provar que o contrato foi mantido.

Se a aplicação não subir no estado original, registre o motivo no resumo e siga com o que for possível validar.

### 3.2 Plano e estrutura

Monte a estrutura de diretórios alvo seguindo `mvc-guidelines.md`, adaptada à stack detectada e ao estado atual do projeto:

- Projeto sem camadas: crie todas as camadas.
- Projeto parcialmente organizado: mantenha o que já está certo, mova só o que está no lugar errado e preencha as camadas que faltam. Não renomeie nem mova arquivos sem motivo.

### 3.3 Aplicar as transformações

Trabalhe nesta ordem, que reduz o risco de quebrar o app no meio do caminho:

1. Configuração (segredos, porta, debug, caminho do banco) para um módulo de config lido do ambiente
2. Acesso a dados: models, queries parametrizadas, transações, remoção de estado global
3. Controllers: fluxo, validação, regras de negócio, sem SQL e sem detalhe de HTTP do framework além de entrada e saída
4. Views/Routes: só mapeamento de URL para controller
5. Tratamento de erro centralizado
6. Segurança: senhas, endpoints perigosos, dados sensíveis em resposta e log
7. Performance: N+1
8. APIs deprecated e limpeza (constantes, nomes, código morto)
9. Entry point claro que só monta a aplicação (composition root)

Para cada finding aprovado, aplique o padrão do playbook indicado nele. **O objetivo é corrigir todos.** Só deixe um finding em "Not Fixed" se corrigir for impossível sem quebrar o contrato de um jeito que não é correção de segurança ou de bug, e então explique o motivo. "O playbook não manda" ou "seria muito trabalho" não são motivos.

Cuidados:

- **Scripts auxiliares fazem parte do projeto** (seed, migração, CLI de carga de dados). Eles passam pelas mesmas regras: config lida do ambiente, constantes nomeadas, nomes claros, logging no lugar de `print`, models e camadas no lugar de SQL solto. Não são exceção e não vão para "Not Fixed".
- **Código novo sem uso é código morto.** Se um service ou util existe e nada o chama, ligue-o ao fluxo onde ele deveria atuar (sem mudar o contrato) ou apague.
- **Autenticação real quando o finding AP-10 existe.** Siga o PB-08: token assinado com expiração, middleware de autenticação e de papel admin, e política de rotas públicas e protegidas.
- Dados existentes continuam válidos. Se mudar o formato de armazenamento (ex.: hash de senha), faça a aplicação continuar aceitando o formato antigo ou migre os dados de seed.
- Crie um `.env.example` com as variáveis novas.
- Atualize o README do projeto e qualquer arquivo de exemplo de requisições (`.http`, coleções) com a nova estrutura, as variáveis de ambiente e os headers novos, para a documentação bater com o código.
- Atualize o manifesto de dependências só se adicionou algo.
- Remova arquivos que ficaram sem uso depois de mover o conteúdo.

### 3.4 Validação

1. Instale as dependências em ambiente isolado se ainda não estiverem instaladas.
2. Suba a aplicação refatorada pelo entry point. Ela precisa iniciar sem erro.
3. Chame **todos** os endpoints do inventário com os mesmos dados do baseline e compare status e corpo. Nas rotas que passaram a exigir login, faça o login de verdade, use o token e compare com o baseline; sem token, a resposta tem que ser 401 ou 403. Diferenças só são aceitas nos casos da regra 6 e precisam estar listadas.
4. Exercite os fluxos de erro principais (dado inválido, recurso inexistente) para provar que o tratamento centralizado funciona.
5. Rode de novo todas as buscas do catálogo em **todos** os arquivos do projeto, scripts auxiliares incluídos, e conte o que sobrou, por ID. O resultado esperado é zero. Se sobrou algo que dava para corrigir, corrija agora e repita a validação (passo 6). Só o que for impossível de corrigir fica em "Not Fixed", com o motivo. Uma ocorrência de transição documentada, como ler hash legado para trocar pelo hash novo no login (ver AP-04), não conta como sobra desde que esteja em "Behavior Changes".
6. **Qualquer edição de código depois da validação completa (renomear, limpar, corrigir) exige repetir a validação completa dos passos 2 a 5.** Um teste rápido não substitui a comparação inteira com o baseline. Não declare ✓ para algo validado antes da última edição.
7. Se algo falhar, corrija e repita a validação. Depois de 3 tentativas sem sucesso numa mesma falha, pare e reporte o que falta em vez de esconder.
8. Encerre os processos que você iniciou e apague bancos e arquivos temporários de teste. Antes de subir a versão original e de novo antes de subir a refatorada, confirme que a porta está livre. No Windows, o executável do venv é um launcher que cria um processo filho: encerre o processo que escuta na porta **e** o pai dele, senão sobra um servidor antigo respondendo e você valida contra a versão errada. Depois de encerrar, confira de novo que a porta ficou livre.
9. Quando o baseline e a versão nova divergirem, compare corpo e status campo a campo (ignorando timestamps). Cada diferença tem que ser uma das mudanças de comportamento da regra 6.

### 3.5 Resumo final

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<árvore de diretórios final>

## Changes Applied
<lista curta: finding corrigido -> padrão aplicado>

## Behavior Changes
<mudanças de comportamento intencionais (segurança/bug), ou "none">

## Not Fixed
<findings que ficaram de fora e o motivo, ou "none">

## Validation
✓ Application boots without errors
✓ <N>/<N> endpoints respond as before (<C> calls compared: <I> identical, <D> different only by the listed Behavior Changes)
✓ Zero anti-patterns remaining   (ou: ✗ <N> anti-patterns remaining: <IDs>, ver Not Fixed)
================================
```

Use ✓ só para o que foi de fato executado e passou. Use ✗ para o que falhou ou sobrou, com a causa. A linha "Zero anti-patterns remaining" só pode aparecer com ✓ quando "Not Fixed" for "none". Se "Not Fixed" tiver qualquer item, use a versão ✗ com os IDs, sem ressalvas entre parênteses que contradigam o título. O primeiro número de "endpoints respond" conta endpoints do inventário (não chamadas), e precisa ser igual ao total do inventário.
