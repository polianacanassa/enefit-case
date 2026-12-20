# Verificação — PR-01

Veredito: APROVADO COM RESSALVAS

Diff verificado: `git diff origin/main...claude/clever-johnson-45fgwn` (HEAD `6a3cae8`, merge-base `a953e27`). Hipóteses relacionadas: nenhuma.
Execuções: `pytest` 45 passaram; `bandit -r scripts tests` sem achado médio ou alto; `pip-audit -r requirements-dev.txt` sem vulnerabilidade conhecida; `python scripts/auditar_pr.py PR-01 --base origin/main` reprova (falta `qa.md`, o esperado nesta etapa) com código de saída 1.

## Achados
| # | Severidade (crítica/alta/média/baixa) | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| 1 | média | A (afirmação sem evidência) | `scripts/auditar_pr.py:97-111` (afirmação em `:9`) | A checagem "etapas na ordem do processo" usa só o primeiro commit que **adicionou** cada arquivo e compara com `<` estrito. Por isso ela não detecta duas violações comuns. (a) `tarefa.md`, `verificacao.md` e `qa.md` adicionados no mesmo commit têm o mesmo horário e passam. (b) Se o código muda depois da verificação e do QA (uma revisão sem nova verificação), o PR passa, porque a data em que o arquivo foi adicionado não muda. O texto da linha 9 ("as etapas foram feitas na ordem do processo") promete mais do que o código entrega. | Script em repositório temporário (`scratchpad/chk/edge.py`): os três arquivos no mesmo commit dão `Etapas na ordem do processo = True`; um commit de código posterior aos vereditos dá `aprovado = True`. Nenhum teste em `tests/test_auditar_pr.py` cobre esses dois casos. |
| 2 | baixa | B (variável de ambiente) / A (afirmação) | `.env.example:1`; `scripts/baixar_dados.sh:28` | `.env.example` manda copiar para `.env` e preencher, mas nada no diff lê o `.env`: `baixar_dados.sh` só usa `KAGGLE_API_TOKEN` se ele já estiver exportado no ambiente. Quem preencher o `.env` e rodar o script fará uma chamada sem autenticação. O script segue com o aviso "KAGGLE_API_TOKEN não definido" e o curl falha com HTTP 401. | `.env.example:1`: `# Copie para .env (que fica no .gitignore) e preencha.`; `grep '\.env' scripts/baixar_dados.sh` não encontra nada que carregue o arquivo. |
| 3 | baixa | A (cálculos/regex) | `scripts/auditar_pr.py:38`, `:39` | `PADRAO_HIPOTESE = \bH\d{2}\b` não reconhece hipóteses com 3 dígitos: uma tarefa que cite `H100` não teria a hipótese checada, e o portão seria pulado sem aviso. Além disso, `PADRAO_STATUS = ^Status:\s*(\S+)` deixa `\s*` atravessar a quebra de linha. Isso é menos rígido que o veredito, que exige o valor na mesma linha. | `PADRAO_HIPOTESE.findall("Usa H100")` → `[]`; o arquivo `Status:\naprovada` é aceito como aprovado (`checar_hipoteses(...).ok = True`). Os arquivos reais em `origin/main:hipoteses/` usam `Status: aprovada` na linha 3 e funcionam. |
| 4 | baixa | A | `scripts/auditar_pr.py:196-198` | A presença do agente no CSV é conferida com `startswith`. Por isso qualquer nome com o mesmo prefixo conta como o agente: `programador-revisor` conta como `programador`, e `qa...` como `qa`. O comentário cita só o caso `programador (sonnet)`. | `checar_uso_ia` com a única linha `PR-07,programador-revisor` → `ok = True`. |
| 5 | baixa | A | `scripts/auditar_pr.py:135-155` | Um PR que **remove** do Git um arquivo versionado em `data/` reprova na checagem do diff, porque `git diff --name-only` também lista os arquivos apagados. Um PR de limpeza, que é o que a regra quer, ficaria bloqueado. | Repositório temporário com `data/old.csv` na base e `git rm` no PR: `checar_diff` → `False`, `['no diff: data/old.csv']`. |
| 6 | baixa | A | `scripts/auditar_pr.py:253-255` | A tarefa pede código de saída 0 ou 1, mas um nome de PR inválido sai com 2 (o argparse também sai com 2). É defensável, mas não está na especificação nem no README. | `return 2`; o teste `test_nome_de_pr_invalido_e_recusado` fixa o valor 2. |
| 7 | baixa | A (afirmação sem evidência) | `agentes/registro/uso_ia_execucoes.csv:6`, `:8` | As linhas do programador dizem `fonte=estimado`, mas trazem tokens e usd vazios, ou seja, nenhuma estimativa. A linha do verificador (`:7`) também deixa o `esforco` vazio. Além disso, `agentes/processo.md` diz que a fonte do uso de IA "será definida no PR-01", e o diff não define essa fonte. A tarefa (`agentes/registro/PR-01/tarefa.md`) não pedia isso, mas a pendência do processo continua aberta. | `2026-12-20,PR-01,programador,claude-sonnet-5-5,,,,,estimado,"...tokens e usd nao medidos..."` |
| 8 | baixa | B (dependências) | `requirements-dev.txt:2` | `pytest` sem versão fixada. A origem é conhecida e o `pip-audit` não acusa nada, mas o build não é reprodutível. | `pytest` (sem `==`/`>=`). |
| 9 | baixa | B (bandit) | `scripts/auditar_pr.py:24`, `:52`, `:119` | O bandit acusa B404, B603 e B607 (uso de subprocess, `git` por caminho parcial), todos de severidade baixa. Não há `shell=True`. O comando de testes vem de `--comando-testes`, um argumento do operador dividido com `shlex.split`, não de conteúdo externo. Por isso nenhum desses achados é explorável no uso previsto. Os 35 B101 (`assert`) em `tests/` não são relevantes. | Saída do `bandit -r scripts`: 4 achados, todos `Severity: Low`. |

Pontos conferidos sem achado:
- `scripts/baixar_dados.sh` não tem credencial no código. O token vai para o curl por stdin (`--config -`, com `printf` embutido no bash), sem aparecer na lista de processos. `--proto '=https'` também restringe os redirecionamentos. O download vai para `.parcial` e só é renomeado no sucesso. O zip é testado antes de extrair, e o Python roda com `-I`.
- `.gitignore` não foi alterado: `data/` e `.env` continuam nele.
- Nenhum segredo no diff nem no histórico da branch (`git log -p origin/main..claude/clever-johnson-45fgwn`).
- O nome do PR é validado por `fullmatch(PR-\d{2,})` antes de virar caminho, e a base que começa com `-` é recusada (sem injeção de opção no git).
- Critérios de aceite: há testes que reprovam o PR sem `verificacao.md`, sem veredito (7 variantes) ou sem linha de uso de IA (por agente e por frente errada), e um teste que aprova o PR completo. Todos passam.

## Itens do checklist não aplicáveis
- A: vazamento temporal, vazamento na validação, junções e cálculos de métricas ou unidades. O PR não toca em dados, atributos nem modelo.
- A: tratamentos (descarte, truncamento, imputação). Não há nenhum.
- B: SQL parametrizado, validação de entradas da API e do painel, conexão somente leitura ao banco. Não há SQL, API, painel nem banco no diff.
- B: Docker e GitHub Actions. Não há nenhum no diff.
- B: `.claude/agents/`. Não foi alterado no diff.

## O que não consegui verificar e por quê
- Não verifiquei se a API do Kaggle aceita o token como `Authorization: Bearer`, nem se o download e a extração funcionam de ponta a ponta. A revisão é estática: não chamei o Kaggle e não rodei `baixar_dados.sh`.
- Não verifiquei se o curl instalado na máquina do usuário descarta o cabeçalho `Authorization` em redirecionamentos para outro host. O curl faz isso desde a 7.58, mas a versão local não é conhecida.
- O `pip-audit` cobriu só `requirements-dev.txt`. O repositório não tem `requirements.txt`, então não há dependências de execução para auditar.
