# Relatório — PR-02: Leitura e tratamento das bases

Status: APROVADO PELO PROCESSO
Complexidade: alta
Detalhe da criticidade: alta. O PR define o relógio dos dados (o que existe às 11h de D-1), que é o risco central do case. A verificação inicial (commit fe0bd18) achou vazamento crítico de 1 h do histórico em 294 dias de horário padrão; a revisão 1 corrigiu (6060d97) e as reverificações seguintes aprovaram com ressalvas. A decisão de truncar em zero a neve e a precipitação previstas (decisão 15; era 14 antes da renumeração do merge) e a divergência da tabela do `CLAUDE.md` seguem para o portão humano.
Escopo: 24 arquivos / +2912 −2 linhas (`git diff --shortstat origin/main...HEAD`, HEAD 53cbc60; base `origin/main` = 4daba38)
Revisões: 4 (rev.1 após verificação reprovada; rev.2 após reverificação com ressalvas; rev.3 após achado do QA; rev.4 após a primeira auditoria reprovar por ordem, com merge da main (PR-03), renumeração da decisão para 15 e achados R4-2 a R4-7)

Esta é a segunda auditoria, depois da revisão 4. Contexto registrado: o QA da rev.4 rodou em paralelo ao verificador da rev.4b, por pedido do usuário; o achado R4b-1 (baixo) ficou aberto por decisão do usuário.

Resultado do script: `python scripts/auditar_pr.py PR-02` (base padrão `main`) e `python scripts/auditar_pr.py PR-02 --base origin/main` deram APROVADO PELO PROCESSO nas duas execuções, com as 7 checagens OK. O `main` local está em e339810, não em `origin/main` (4daba38); com a base local o diff conta 126 arquivos, e o veredito não muda. Este status não aprova o merge.

## Etapas
| Etapa | Veredito | Resumo (1 linha) |
|---|---|---|
| Verificação (verificador) | APROVADO COM RESSALVAS (topo de `verificacao.md`, rev.1 sobre 97a6490); reverificação rev.2 APROVADO COM RESSALVAS (até b789180); delta rev.3 APROVADO COM RESSALVAS (até f48605a); delta rev.4 APROVADO COM RESSALVAS (até 97cffb0); delta rev.4b APROVADO COM RESSALVAS (até 4bcd5f2) | Pipeline reexecutado no scratchpad com saídas idênticas a `data/processado/`; sem vazamento temporal no HEAD verificado (`disponivel_para` igual ao `data_block_id` em 636 dias); bandit e pip-audit sem achados; pytest 458 ok e 3 xfail (PR-01). Aberto: R4b-1 (baixa). Nenhum veredito de verificação cobre o commit 53cbc60, que altera 3 linhas de teste (ver C5) |
| Testes funcionais (qa) | APROVADO (topo de `qa.md`, rev.2, sobre b789180); APROVADO na rev.3 (`qa.md`, Revisão 3, delta 7569f79..HEAD); APROVADO na rev.4 (`qa.md`, Revisão 4, delta f48605a..HEAD, commit 53cbc60) | Achado de código da rev.2 (neve acumulada negativa) resolvido pela decisão de truncagem na rev.3; rev.4 corrigiu o assert do R4-1 e rodou 7 testes funcionais e 48 unitários/integração (sem a suíte inteira nesta rev.4) |
| Auditoria (script) | APROVADO PELO PROCESSO (esta rodada, HEAD 53cbc60, base `main` e base `origin/main`) | 7 de 7 checagens OK nas duas bases: arquivos de etapa, vereditos, ordem, testes, diff sem `data/` e `.env`, hipóteses aprovadas, linhas de uso de IA |

## Achados que pedem atenção humana

Copiados sem resumo nem remoção. Cada item traz o arquivo de origem e o estado que o próprio arquivo declara. Nenhum achado crítico ou alto está em aberto.

### A. Achados do auditor (esta rodada)

**A1. Ordem das etapas (reprovação da auditoria anterior): resolvido no estado atual.**
- O script aprova a ordem: código do PR em 4bcd5f2 (23:44), verificação em 0ce3ae9 (23:53), QA em 53cbc60 (23:53).
- O commit 99ae8d3, que motivou a reprovação anterior, entra no delta verificado na rev.4 (`agentes/registro/PR-02/verificacao.md`, Revisão 4, delta f48605a..97cffb0) e no QA da rev.4 (`agentes/registro/PR-02/qa.md`, Revisão 4, delta f48605a..HEAD).
- Cabe ao humano confirmar que a ordem coberta é a desejada.

**A2. Base `main` local desatualizada.**
- `main` local em e339810; `origin/main` em 4daba38 (merge do PR #8, PR-03).
- Com `main` local: 126 arquivos, +13808 −1. Com `origin/main`: 24 arquivos, +2912 −2. O veredito do script é o mesmo nas duas bases.
- Atualizar o `main` local ou fixar a base em `origin/main` é decisão humana. Este relatório usa `origin/main`.

**A3. Linha de uso de IA do commit 99ae8d3: resolvido.**
- `agentes/registro/uso_ia_execucoes.csv` tem a linha do programador "Ajuste pos-verificacao da revisao 3 (commit 99ae8d3)". A dúvida sobre a execução que fez o merge e as correções de 4bcd5f2 segue em C6.

### B. Achado aberto da verificação mais recente (rev.4b)

**R4b-1 (baixa), `docs/tratamento.md:70`. Aberto por decisão do usuário; não bloqueia.**
- Texto: "Uma medição anterior deste PR deu 294 dias e a verificação independente, 292". Os 294 vieram da primeira verificação independente (fe0bd18) e não de uma medição do código ou da doc do PR. A doc só os adotou depois, na rev.1. E "a verificação independente", no singular, não diz qual das verificações deu 292. A frase não cita fonte, mas também não aponta para um lugar errado (que era o problema do R4-4), e o número válido está certo. Corrigir é opcional e não justifica um novo ciclo.
- Evidência (rev.4b): `git log -S "294 dias" -- docs agentes/registro/PR-02`: a primeira ocorrência é fe0bd18 (verificação, achado 4: "também não vale nesses 294 dias"). Em `docs/tratamento.md`, o número só aparece a partir de 97a6490 (rev.1, linhas 62-63).

### C. Achados da rev.4 e da rev.4b e situação declarada

| # | Severidade | Arquivo:linha | Situação declarada no registro |
|---|---|---|---|
| R4-1 | média | `tests/funcionais/test_pr02_funcional.py:667`, `:506`, `:652` | Fechado pelo QA no commit 53cbc60 (`assert "## 15. Truncar" in dec and "com_neve" in dec`; comentário e nome do teste atualizados). O QA registra que a mutação do título da decisão 15 é detectada. Não verificado pelo verificador (ver C5). |
| R4-2 | média | `agentes/registro/uso_ia_execucoes.csv` | Aplicada em 4bcd5f2 (linha do programador do merge `97cffb0` e das correções). Dúvida sobre execução única ou dupla: ver C6. |
| R4-3 | baixa | `docs/tratamento.md:25` | Aplicada (rev.4b): "decisões 2 (H13) e 15; H27". |
| R4-4 | baixa | `docs/tratamento.md:70` | Aplicada (rev.4b). Atribuição da frase dos 294 dias: ver R4b-1. |
| R4-5 | baixa | `src/dados/clima.py:6-8` e `:59-61` | Aplicada (rev.4b): aspas removidas das citações, referências a H03 (linhas 9 e 23) e H04 (linha 52) conferidas; aviso dos lags de 48 h e 168 h na docstring de `clima_por_condado`. |
| R4-6 | baixa | `docs/tratamento.md:169-172` | Aplicada (rev.4b): `docs/tratamento.md:173-175` separa o que a mutação mediu do que não foi medido. |
| R4-7 | baixa | `tests/test_dados_tratamento.py:143-145` | Aplicada (rev.4b): linhas em branco restauradas (`:145-146`). |

Texto integral de R4-1 (rev.4, de `agentes/registro/PR-02/verificacao.md`): "A renumeração não chegou ao teste funcional. `assert "## 14." in dec` agora casa com o título da decisão 14 da `main` (H15, picos de preço), não com a truncagem. O teste passa pelo motivo errado: se o título `## 15.` da truncagem sumir, ele continua verde. O comentário da linha 506 ("Revisão 3 (decisão 14)") e o nome `test_r3_e_decisao_14_e_doc_batem_com_os_numeros_medidos` também apontam para o número antigo." Evidência: `hipoteses/decisoes.md:103`: `## 14. H15 confirmada — os picos de preço…`; `:111`: `## 15. Truncar em zero o snowfall…`.

### D. Achados das verificações rev.1 a rev.3 sem situação declarada na verificação mais recente

Os achados abaixo não têm situação declarada nas tabelas da rev.4 e da rev.4b. O registro não diz se foram fechados; ficam listados para conferência humana.

**Rev.1 (topo de `verificacao.md` antes da rev.2; veredito APROVADO COM RESSALVAS; 6 baixas):**
- **Achado 1 (baixa)**, `docs/tratamento.md:62-63`. Situação: corrigido na rev.1 (commit 3fa7141); a rev.2 e a rev.4b conferiram a conta (292 dias).
- **Achado 2 (baixa)**, `docs/tratamento.md:123-124`. Sem situação declarada. Texto: a "prova 2" afirma invariância "base a base, em 9 dias consecutivos de junho **e** num dia de inverno". Os testes não sustentam isso. A invariância base a base roda só em um dia de junho. No inverno ela cobre só o histórico. O teste de 9 dias confere só máximos, não invariância. A função em si está correta: a checagem contra o `data_block_id`, em todos os dias e bases, não achou divergência.
- **Achado 3 (baixa)**, `tests/test_dados_integracao.py:10-11`. Sem situação declarada. Texto: os testes de integração (528 nulos, 448 linhas, chaves únicas, blocos do histórico) leem os Parquet já gravados em `data/processado/`. O único `skip` é a ausência de `contagens.json`. Nada confere que os artefatos vieram da versão atual do código. Um `data/processado/` antigo passaria sem reexecutar o pipeline. Hoje não há problema (saída reproduzida). No CI, o teste sintético (`tests/test_dados_pipeline_sintetico.py`) cobre o código.
- **Achado 4 (baixa)**, `src/dados/clima.py:70`; `src/dados/pipeline.py:49`; `src/dados/tratamento.py:92-93`; `docs/tratamento.md:46-48`. Sem situação declarada. Texto: a orientação de filtrar `hora_repetida` não serve para `historico_condado`, que não tem essa coluna. Nessa tabela, a hora repetida do outono tem 2 linhas por condado (`ocorrencia` 1 e 2). Uma junção por (county, datetime) no PR-04 duplica linhas do alvo se não filtrar `ocorrencia`. Exemplo: lag de 48 h do alvo de 01/11/2022 03:00 cai em 30/10/2022 03:00. O doc diz que "o histórico tem `ocorrencia` na chave", mas não diz qual ocorrência usar. Nenhuma junção deste PR duplica linhas. Evidência: 32 linhas com `ocorrencia` = 2 (16 condados × 2 outonos).
- **Achado 5 (baixa)**, `src/dados/clima.py:3-6`; `docs/tratamento.md:77-78`. Sem situação declarada. Texto: o condado 12 recebe a média nacional das 112 estações. O texto da decisão 7 é "sem vizinhos e sem média nacional". O código lê isso como "sem média nacional como atributo extra" e não cita a fonte da regra do condado 12. A regra é rastreável, mas as fontes H03 e H04 não são citadas no código.
- **Achado 6 (baixa)**, `src/dados/disponibilidade.py:9-10`, `19-22`; `docs/tratamento.md:61-64`, `114`. Situação: ligado ao item C2 (divergência com o `CLAUDE.md`). Texto: duas leituras divergem da letra da tabela do `CLAUDE.md`, e a tabela não foi atualizada. (a) No histórico, "até D-1 às 10h" foi lido como rótulo UTC+3, ou seja, 09h local no horário padrão. (b) Na previsão, a seleção é pela data de `forecast_datetime`, o que dá `hours_ahead` 23–46 no horário padrão. O `CLAUDE.md` diz 22–45. As duas leituras são as corretas segundo o `data_block_id` e não vazam. Mas o próprio doc deixa a confirmação para o portão.

**Rev.2 (delta de0c5cf..b789180; 6 baixas):**
- **R2-1 (baixa)**, `docs/tratamento.md:47-50`; `src/dados/clima.py:59-62`. Situação: parcial. Aviso dos lags no doc aplicado (rev.4); docstring corrigida em rev.4b (R4-5). Texto: a orientação "use só `hora_repetida` = False" vale para junções na mesma hora. Nos lags de 48 h e 168 h do PR-04, linhas do alvo cujo lag cai na hora repetida ficam sem par com o filtro e duplicadas sem ele. Evidência: 264 linhas por lag (126 + 138).
- **R2-2 (baixa)**, `docs/tratamento.md:83`; `src/dados/clima.py:6-7`. Situação: parcial; doc aplicada (rev.4), código corrigido em rev.4b (R4-5). Texto original: aspas atribuíam à H03 frase que não existe literalmente.
- **R2-3 (baixa)**, `docs/tratamento.md:84-86`; `src/dados/clima.py:8-9`. Situação: aplicada em `docs/tratamento.md:188-189` (pendência 4), segundo a rev.4. Texto: ler a decisão 7 como recusa só da média nacional adicional é interpretação de decisão humana do portão, não listada em "Pendências para o portão".
- **R2-4 (baixa)**: aplicada (`docs/tratamento.md:178`, "três leituras").
- **R2-5 (baixa)**: aplicada, com referência imprecisa (`docs/tratamento.md:70`, ver R4-4 e R4b-1).
- **R2-6 (baixa)**, `src/dados/pipeline.py:29-34`; `docs/tratamento.md:13-14` e `149-150`. **Sem situação declarada.** Texto: `hash_do_codigo` cobre só `src/dados/*.py` (nome e bytes, primeiro nível). Uma saída gerada com o mesmo código a partir de outra entrada ou com outra versão de pandas/pyarrow/holidays passa no teste. Evidência: `pipeline.py:32` usa `glob("*.py")`; subpacotes não entram no hash (hoje não existem, então o efeito prático é nulo).

**Rev.3 (delta 7569f79..f48605a; 4 baixas):**
- **R3-1 (baixa)**, `docs/tratamento.md:166`; `tests/test_dados_integracao.py:75-98`: aplicada (`docs/tratamento.md:166-172`, rev.4).
- **R3-2 (baixa)**, `tests/test_dados_tratamento.py:134-143`; `docs/tratamento.md:167`: aplicada e confirmada por mutação (rev.4).
- **R3-3 (baixa)**, `hipoteses/decisoes.md:119`; `src/dados/tratamento.py:128`: aplicada (rev.4; `hipoteses/decisoes.md:125`).
- **R3-4 (baixa)**, `hipoteses/decisoes.md:121`: aplicada (rev.4; `hipoteses/decisoes.md:127`, "é uma inferência, que o PR-04 confirma").

**Achado crítico da verificação inicial (commit fe0bd18, veredito REPROVADO, sobre HEAD 72adc88), mantido como registro:**
- **Crítica (histórico, vazamento temporal)**, `src/dados/disponibilidade.py:15-16`, `:33-35`, `:64-65`; `src/dados/neve.py:58`; `tests/test_dados_disponibilidade.py:15-16`; `docs/tratamento.md:97`, `:105-109`. O corte do histórico era aplicado sobre a hora local já convertida (`datetime <= D-1 10:00`), enquanto a janela de disponibilidade do arquivo é definida pelo rótulo bruto. No horário padrão, hora local = rótulo − 1 h, então o filtro aceitava o rótulo D-1 11:00, que pelo `data_block_id` só chega no bloco de D+1. Em 294 dos 637 dias, `disponivel_para(D)` devolvia 1 hora por estação (112 linhas) não disponível às 11h de D-1. O atributo de neve herdava o erro (`neve.py:58`). Estado declarado: corrigido na rev.1 (commit 6060d97), reverificado em de0c5cf e confirmado na rev.2 e na rev.4b (`disponibilidade.py` sem mudança de regra; 0 divergências contra o `data_block_id` em 636 dias).
- **Média (hora repetida do outono descartada)**, `src/dados/tratamento.py:68-71`, `:83-84`, `:106-108`, `:117`. As duas cópias da hora repetida eram descartadas (448 linhas do histórico e 896 da previsão), sem decisão de portão que mandasse. Estado declarado: corrigido na rev.1 (commits 0e78902 e b124418).

### E. Pendências para o portão humano

- **C1. Decisão de truncagem (15; era 14 antes da renumeração do merge 97cffb0).** Truncar em zero `snowfall` e `total_precipitation` previstos. A aprovação humana não consta no diff (quem aprovou, quando). `docs/tratamento.md:161-162` diz "O portão escolheu"; `hipoteses/decisoes.md:111`. Cabe ao portão confirmar.
- **C2. Divergência entre o código e a tabela do `CLAUDE.md`.** Histórico por `data_block_id` (rótulo) em vez da hora local das 10h de D-1; `hours_ahead` 23–46 no horário padrão em vez de 22–45; preço e gás "D-1" lidos como publicação em D-2 (a conferir). O `CLAUDE.md` não foi alterado. Fonte: `docs/tratamento.md` (pendências do portão), `agentes/registro/PR-02/verificacao.md` (achado 6 da rev.1 e "O que não consegui verificar"). Fora do escopo das verificações: se o mercado real publica no horário declarado, e se a convenção de fuso da previsão (EET/EEST e rodada às 23h UTC) é a verdadeira.
- **C3. Neve acumulada e H04.** O resultado da H04 usado na decisão 10 não foi reexecutado com a truncagem (rev.3, R3-4). A verificação rev.3 declara que a afirmação é inferência; a rev.4 aplicou a redação "é uma inferência, que o PR-04 confirma".
- **C4. Estado da árvore de trabalho (histórico).** Na rev.3, `tests/funcionais/test_pr02_funcional.py` tinha modificação não commitada às 23:02 UTC. Foi commitada em 92b7044. Árvore limpa no momento desta auditoria (`git status` vazio).
- **C5. Alteração do QA depois da verificação rev.4b (novo nesta auditoria).** O commit 53cbc60 altera `tests/funcionais/test_pr02_funcional.py` (3 linhas: `:667`, `:506`, `:652`), depois da verificação 4b (0ce3ae9). O verificador 4b declarou que não verificou essa alteração (`verificacao.md`, Revisão 4b, "O que não consegui verificar"): a alteração estava não commitada no momento da verificação. O script aceita a ordem (testes do QA até o commit do `qa.md`), mas nenhum verificador revisou a mudança.
- **C6. Uso de IA: execução única ou dupla (novo nesta auditoria).** O verificador 4b registrou que o merge `97cffb0` e as correções de `4bcd5f2` têm uma só linha de programador no `uso_ia_execucoes.csv`. Os commits trazem o mesmo `Claude-Session`, compatível com uma execução só, mas o diff não prova isso. Se tiverem sido duas execuções, falta uma linha. Não confirmado.
- **C7. Escopo do QA da rev.4 (observação de processo).** O QA da rev.4 rodou só no delta (f48605a..HEAD), em paralelo ao verificador 4b, por pedido do usuário. Não rodou a suíte inteira nesta rev.4; o verificador 4b registrou 458 passam e 3 xfail (PR-01).

### F. Notas do QA (sem reprovação)

- Rev.2 (b789180): achado de código, `test_neve_acumulada_nao_e_negativa` falhou (180 condado-dias com neve acumulada entre −0,0019 e 0 cm, por `snowfall` previsto com ruído negativo). Resolvido na rev.3 pela truncagem (decisão 15). Sem nova falha no QA da rev.3 e da rev.4.
- Pico de ~3,8 GB de memória no pipeline sobre a previsão (3,4 M de linhas); pode pesar em CI pequeno.
- A truncagem tem viés positivo pequeno por construção (média das truncadas ≥ média das brutas), já registrado na decisão 15.
- Pendências de leitura do `CLAUDE.md` (histórico por `data_block_id`, `hours_ahead` 22–45 vs 23–46, preço do dia D-1) seguem para o portão (C2).
- Rev.4 do QA: nenhum achado novo.

### G. Divergências entre a descrição do programador e os registros

A descrição abaixo foi escrita para a revisão 1 e não foi reescrita. Divergências verificadas:
- Não reflete as revisões 2, 3 e 4 (`hora_repetida` nas tabelas por condado, testes funcionais, decisão de truncagem da neve e da precipitação previstas, merge com a main, verificação da rev.3 e da rev.4).
- "Testes: 271 passed, 3 xfailed" é o número da rev.1. A rev.4b registra 458 passam e 3 xfail (PR-01).
- "A faixa `hours_ahead` 22–45 do CLAUDE.md não vale em 294 dias" é o número da rev.1. A verificação corrige para 292 dias de horário padrão (achado 1 da rev.1; conferido nas rev.2 e rev.4b).
- "Ressalvas das verificações" traz como decisão pendente truncar a neve negativa "ou documentar"; a decisão foi tomada (decisão 15, rev.3). Essa pendência não aparece como resolvida na descrição.
- "Riscos conhecidos" e "Notas para próximas tarefas" não citam a decisão de truncagem da neve e da precipitação nem o commit 99ae8d3.

## Descrição do programador

Colada sem alteração de `/tmp/claude-0/s/444924167062/scratchpad/pr2.md` (versão da revisão 1; ver seção G). Não foi reescrita.

## Objetivo
PR-02: leitura e tratamento das bases aplicando `hipoteses/decisoes.md`, com Parquet em `data/processado/` (fora do Git) e a função que devolve só o que existe às 11h de D-1. Tarefa em `agentes/registro/PR-02/tarefa.md`.

## O que mudou
- `src/dados/`: `leitura`, `tratamento`, `clima`, `fuso`, `calendario` (holidays EE 0.111), `neve` (H04), `disponibilidade` (`disponivel_para(D, bases)`) e `pipeline`.
- Contagens: 528 alvos nulos descartados; histórico com 790.274 linhas deslocadas, 448 linhas de hora repetida do outono mantidas e sinalizadas, 224 linhas inexistentes na primavera e 4 duplicadas no CSV bruto descartadas; previsão com 896 linhas de hora repetida sinalizadas e radiação truncada em zero.
- `docs/tratamento.md`, `requirements.txt` e linhas de uso de IA.
- Testes: 271 passed, 3 xfailed; `tests/test_dados_pipeline_sintetico.py` roda o pipeline sem `data/`.

## Revisão 1 (após verificação reprovada)
- **Crítico:** o histórico agora é cortado pelo rótulo (= `data_block_id` ≤ o de D). Em hora local, D-1 09h no inverno e 10h no verão. Antes, 112 linhas a mais entravam em 294 dos 637 dias, e a neve herdava o erro.
- **Médio:** a hora repetida do outono não é mais descartada (`hora_repetida`, `ocorrencia`); conciliação com o "cerca de 448" refeita no documento.
- **Baixos:** "13 de 49" estações, `hours_ahead` 22–45 só no verão (23–46 no horário padrão), afirmação de mutação trocada por testes reproduzíveis, "24 timestamps" corrigido, guarda do alvo exige o dia de troca, teste sintético sem `data/`, `numpy` e teto do `pandas` no `requirements.txt`. O B101 do bandit nos testes não pede ação.

## Ressalvas das verificações (todas baixas, sem achado no código)
- Verificação 2, delta da rev.2: a orientação `hora_repetida` = False vale para junções na mesma hora; nos lags de 48 h e 168 h do PR-04 há 264 linhas do alvo sem par (ou duplicadas) na hora repetida; a frase da H03 entre aspas é paráfrase (texto real em `H03...md:9` e `:23`); ler a decisão 7 como recusa só da média nacional adicional é interpretação a confirmar no portão; "duas leituras" lista três itens; o hash de código cobre só `src/dados/*.py`.
- QA: `neve_acumulada_cm` pode ser levemente negativa (180 condado-dias, mínimo −0,0019 cm) porque `snowfall` previsto tem ruído negativo; não muda `com_neve`. Decisão pendente: truncar em zero (como a radiação, H13) ou documentar.

## Decisões e alternativas descartadas
- Disponibilidade do histórico pelo `data_block_id` (decisão do portão), e não pela hora física local.
- Preços e gás: "D-1" lido como preço do dia D-1 publicado em D-2. A conferir contra o `CLAUDE.md`.
- Neve: soma as horas previstas que existem nos dias de troca; o observado corta em 09h local no inverno (a H04 usava 10h local).

## Como testar localmente
```bash
pip install -r requirements.txt
PYTHONPATH=src python -m dados.pipeline --entrada data/extraido --saida data/processado
python -m pytest
```

## Riscos conhecidos
- 4 linhas duplicadas no CSV bruto do histórico descartadas sem critério melhor; 2 radiações nulas na previsão mantidas.
- A faixa `hours_ahead` 22–45 do `CLAUDE.md` não vale em 294 dias; o `CLAUDE.md` não foi alterado.
- Causa do fuso fixo UTC+3 é inferida (decisão 1); impacto a medir no PR-04.
- Os testes de integração só rodam com `data/processado/` presente.

## Código de terceiros (com links)
Nenhum código da comunidade. Reaproveita `src/enefit/tratamento_precos.py` do PR anterior.

## Notas para próximas tarefas
- Imputação (ou não) das 2 radiações nulas.
- Ajustar a nota de `hours_ahead` no `CLAUDE.md`.
- Lags e graus-dia no PR-04; validação temporal no PR-03.

---
🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01Afg292ukjjd5GpitfLx4qj

## Uso de IA
Linha consolidada em `agentes/registro/uso_ia.csv` (PR-02):

PR-02,PR-02,APROVADO PELO PROCESSO,alta,"alta: define o relogio dos dados (vazamento temporal). A verificacao inicial achou vazamento critico de 1 h do historico em 294 dias, corrigido na revisao 1",24,2914,4,,,,,,,,,"Segunda auditoria, depois da revisao 4 (HEAD 53cbc60). Script scripts/auditar_pr.py PR-02: APROVADO PELO PROCESSO com a base padrao main e com --base origin/main (7 checagens OK nas duas). Base main local desatualizada (e339810; origin/main 4daba38): com ela o diff conta 126 arquivos e +13808 -1; com origin/main, 24 arquivos e +2912 -2 (valores registrados). Revisoes = 4 (rev.1 a rev.4). Consolidado de uso_ia_execucoes.csv (frente PR-02): programador 6 execucoes (inicial, revisoes 1 a 4, ajuste 99ae8d3), verificador 6 (inicial, reverificacao, deltas rev.2, rev.3, rev.4 e rev.4b), qa 3 (rev.2, rev.3, rev.4), auditor 2 (auditoria anterior, reprovada por ordem; esta). Tokens e usd nao medidos em nenhuma execucao: fonte estimado, pct_* e usd_* vazios. Duvida aberta: se o merge 97cffb0 e as correcoes 4bcd5f2 foram uma execucao so (uma linha de programador). Aberto: R4b-1 (baixa). Descricao do PR colada e divergente da rev.4 (ver relatorio)."

Linhas de execução em `agentes/registro/uso_ia_execucoes.csv` (frente PR-02). Todo o uso de tokens e de custo do PR-02 é estimado ou não medido; `pct_*` e `usd_*` ficam vazios.
