# Relatório — PR-02: Leitura e tratamento das bases

Status: REPROVADO PELO PROCESSO
Complexidade: alta
Detalhe da criticidade: alta. O PR define o relógio dos dados (o que existe às 11h de D-1), que é o risco central do case. A verificação inicial (commit fe0bd18) achou vazamento crítico de 1 h do histórico em 294 dias de horário padrão; a revisão 1 corrigiu (6060d97) e a reverificação aprovou com ressalvas. A decisão de truncar em zero a neve e a precipitação prevista (decisão 14) e a divergência da tabela do `CLAUDE.md` seguem para o portão humano.
Escopo: 22 arquivos / +2623 −1 linhas (`git diff --shortstat origin/main...HEAD`, HEAD 99ae8d3)
Revisões: 3 (rev.1 após verificação reprovada; rev.2 após reverificação com ressalvas; rev.3 após achado do QA)

Motivo da reprovação (script `scripts/auditar_pr.py PR-02`, base padrão `main`): **Etapas e código na ordem do processo**. O commit 99ae8d3 altera código do PR (`src/dados/tratamento.py:128`, testes e docs) depois da verificação e do QA da rev.3 (commit 92b7044), e nenhuma etapa cobre esse commit. Os demais itens da auditoria passaram. Detalhe em "Achados que pedem atenção humana", item A1.

## Etapas
| Etapa | Veredito | Resumo (1 linha) |
|---|---|---|
| Verificação (verificador) | APROVADO COM RESSALVAS (topo de `verificacao.md`, sobre HEAD 97a6490); delta rev.2 APROVADO COM RESSALVAS (até b789180); delta rev.3 APROVADO COM RESSALVAS (até f48605a) | Pipeline reexecutado com contagens iguais; sem vazamento temporal no HEAD verificado; 6 achados baixos (rev.1), 6 baixos (rev.2), 4 baixos (rev.3). Nenhum veredito cobre o HEAD 99ae8d3 |
| Testes funcionais (qa) | APROVADO (topo de `qa.md`, sobre b789180, rev.2); APROVADO na rev.3 (linha 109 de `qa.md`) | Achado de código da rev.2 (neve acumulada negativa) resolvido na rev.3 pela decisão 14; suíte funcional 128 ok e 3 xfail (PR-01); demais testes 204 ok. Nenhum veredito cobre 99ae8d3 |
| Auditoria (script) | REPROVADO PELO PROCESSO | Falha em ordem das etapas; OK em arquivos de etapa, vereditos, testes, diff sem `data/` e `.env`, hipóteses aprovadas e linhas de uso de IA |

## Achados que pedem atenção humana

Copiados integralmente das etapas e do auditor, sem resumo nem remoção. Cada item traz o arquivo de origem e o estado que o próprio arquivo declara.

### A. Achados do auditor

**A1. Ordem das etapas e alteração de código depois da verificação e do QA (reprova o PR).**
- Commit 99ae8d3 (`PR-02: ajusta textos e um teste após a verificação da rev.3`) altera `src/dados/tratamento.py:128`, `tests/test_dados_tratamento.py`, `docs/tratamento.md` e `hipoteses/decisoes.md:119`. A mensagem diz "Só documentação, um comentário e um teste unitário; nenhuma saída do pipeline muda." Não consegui conferir essa afirmação. A verificação da rev.3 declara "HEAD verificado: `f48605a`" (`agentes/registro/PR-02/verificacao.md:116`), e o QA da rev.3 avaliou `7569f79..HEAD` no estado de então (`agentes/registro/PR-02/qa.md:79`). O commit 99ae8d3 não foi verificado nem testado pelo QA.
- `agentes/registro/PR-02/verificacao.md` e `agentes/registro/PR-02/qa.md` foram commitados juntos (commit 92b7044), então o script aponta que o qa.md não vem depois do verificacao.md.
- Consequência pelo processo: o PR volta ao programador. Nova verificação e novo QA sobre o HEAD atual são necessários. Não fiz nenhuma dessas correções.

**A2. Base do script: `main` local desatualizado.**
- O `main` local aponta para e339810, e o merge-base com `origin/main` é 8470653. Com a base padrão `main`, o diff conta 110 arquivos e +8197 −1, porque inclui commits de PR-01 e das hipóteses. Com `--base origin/main`, o resultado é 22 arquivos e +2623 −1, e o veredito do script é o mesmo (REPROVADO PELO PROCESSO, mesma falha de ordem).
- Este relatório usa o escopo de `origin/main...HEAD`. Atualizar o `main` local ou fixar a base em `origin/main` é decisão humana.

**A3. Linha de uso de IA sem execução própria para o commit 99ae8d3.**
- O commit 99ae8d3 traz co-autoria de Claude Sonnet 5.5, mas `agentes/registro/uso_ia_execucoes.csv` não tem linha de PR-02 posterior à rev.3 (última: verificador da rev.3, delta 7569f79..f48605a). Não sei se é a mesma execução de programador da rev.3 ou uma execução sem registro. A checagem do script é por papel e passou; o CLAUDE.md exige uma linha por execução. Confirmação humana necessária.

### B. Achados da verificação (estado atual de `agentes/registro/PR-02/verificacao.md`)

**Rev.3 (delta 7569f79..f48605a, veredito APROVADO COM RESSALVAS; sem achado crítico, alto ou médio):**
- **R3-1 (baixa)**, `docs/tratamento.md:166`; `tests/test_dados_integracao.py:75-98`. O doc diz "Se os dados ou o tratamento mudarem, esse teste falha", mas o teste de evidência não chama `tratar_previsao`: ele refaz o `clip` dentro do próprio teste. Prova a evidência da decisão, não o tratamento. A proteção existe por outros testes.
- **R3-2 (baixa)**, `tests/test_dados_tratamento.py:134-143`; `docs/tratamento.md:167`. O teste da média por condado só exige `>= 0`, então não distingue truncar antes ou depois da média. Falta caso em que a ordem muda o resultado.
- **R3-3 (baixa)**, `hipoteses/decisoes.md:119`; `src/dados/tratamento.py:128`. "O histórico não tem nenhum negativo" é literalmente falso: há 424.553 negativos em `temperature` e 674.838 em `dewpoint`. Nas colunas de precipitação e neve, a afirmação é verdadeira.
- **R3-4 (baixa)**, `hipoteses/decisoes.md:121`. O resultado da H04 (razão 3,97 e ganho de 5,39%) "não é afetado pelo atributo binário" foi medido com a definição do pipeline (`neve.py`), que difere da do script da H04 (`neve.py:14-19`). Inferência plausível, não medida na definição da H04.
- Não verificado (rev.3): aprovação humana da decisão 14 no portão. `docs/tratamento.md:161-162` diz "O portão escolheu", mas o diff não traz evidência dessa aprovação (assinatura, data, revisor). Cabe ao portão confirmar.

**Rev.2 (delta de0c5cf..b789180, veredito APROVADO COM RESSALVAS; 6 baixas):**
- **R2-1 (baixa)**, `docs/tratamento.md:47-50`; `src/dados/clima.py:59-62`. A orientação "use só `hora_repetida` = False" vale para junções na mesma hora. Nos lags de 48 h e 168 h do PR-04, linhas do alvo que caem na hora repetida ficam sem par com o filtro e duplicadas sem ele. O doc não avisa. (Declarado tratado em 99ae8d3.)
- **R2-2 (baixa)**, `docs/tratamento.md:83`; `src/dados/clima.py:6-7`. Aspas atribuem à H03 uma frase que não existe literalmente no documento. (Declarado tratado em 99ae8d3.)
- **R2-3 (baixa)**, `docs/tratamento.md:84-86`; `src/dados/clima.py:8-9`. Ler a decisão 7 ("sem vizinhos e sem média nacional") como recusa só da média nacional adicional é interpretação de decisão humana do portão, não listada em "Pendências para o portão". (Declarado tratado em 99ae8d3.)
- **R2-4 (baixa)**, `docs/tratamento.md:154`. "O PR segue duas leituras" e lista três itens. (Declarado tratado em 99ae8d3.)
- **R2-5 (baixa)**, `docs/tratamento.md:68`. Frase remete a um documento externo sem caminho ("A verificação independente citou 292 dias"). (Declarado tratado em 99ae8d3.)
- **R2-6 (baixa)**, `src/dados/pipeline.py:29-34`; `docs/tratamento.md:13-14` e `149-150`. `hash_do_codigo` cobre só `src/dados/*.py` (primeiro nível). Saída com outra entrada ou outra versão de pandas/pyarrow/holidays passa no teste. Sem menção de tratamento no commit 99ae8d3.

**Rev.1 (topo de `verificacao.md`, sobre HEAD 97a6490; veredito APROVADO COM RESSALVAS; 6 baixas, sem marca de fechamento individual no arquivo):**
- **1 (baixa)**, `docs/tratamento.md:62-63`. A contagem "294 dos 637 dias" e "112 estações" da frase sobre `hours_ahead` 22–45 estão erradas: são 292 dias e a tabela por estação. A frase também não cobre a véspera do outono. Commit 3fa7141 declara correção.
- **2 (baixa)**, `docs/tratamento.md:123-124`. A "prova 2" afirma invariância base a base em 9 dias de junho e num dia de inverno; os testes cobrem só um dia de junho para a invariância base a base, e os 9 dias conferem só máximos.
- **3 (baixa)**, `tests/test_dados_integracao.py:10-11`. Os testes de integração leem Parquet já gravado em `data/processado/`; nada confere que os artefatos vieram da versão atual do código (hoje o HEAD reproduz as saídas).
- **4 (baixa)**, `src/dados/clima.py:70`; `src/dados/pipeline.py:49`; `src/dados/tratamento.py:92-93`; `docs/tratamento.md:46-48`. A orientação de filtrar `hora_repetida` não serve para `historico_condado`, que não tem essa coluna; junção sem filtro por `ocorrencia` duplica linhas do alvo no PR-04.
- **5 (baixa)**, `src/dados/clima.py:3-6`; `docs/tratamento.md:77-78`. O condado 12 recebe a média nacional; a rastreabilidade para a decisão 7 é fraca e as fontes H03 e H04 não são citadas no código.
- **6 (baixa)**, `src/dados/disponibilidade.py:9-10`, `19-22`; `docs/tratamento.md:61-64`, `114`. Duas leituras divergem da letra da tabela do `CLAUDE.md`: histórico "até D-1 às 10h" lido como rótulo UTC+3, e `hours_ahead` 23–46 no horário padrão (o `CLAUDE.md` diz 22–45). A tabela do `CLAUDE.md` não foi atualizada. Ver item C2.

**Achado crítico da verificação inicial (commit fe0bd18, veredito REPROVADO, sobre HEAD 72adc88), copiado para registro:**
- **Crítica (histórico, vazamento temporal)**, `src/dados/disponibilidade.py:15-16`, `:33-35`, `:64-65`; `src/dados/neve.py:58`; `tests/test_dados_disponibilidade.py:15-16`; `docs/tratamento.md:97`, `:105-109`. O corte do histórico era aplicado sobre a hora local já convertida (`datetime <= D-1 10:00`), enquanto a janela de disponibilidade do arquivo é definida pelo rótulo bruto. No horário padrão, hora local = rótulo − 1 h, então o filtro aceitava o rótulo D-1 11:00, que pelo `data_block_id` só chega no bloco de D+1. Em 294 dos 637 dias, `disponivel_para(D)` devolvia 1 hora por estação (112 linhas) não disponível às 11h de D-1. O atributo de neve herdava o erro (`neve.py:58`). Os testes não pegavam porque eram todos de junho. Estado declarado: corrigido na rev.1 (commit 6060d97, "histórico disponível pelo rótulo (data_block_id)"), reverificado em de0c5cf (aprovado com ressalvas) e confirmado na rev.2 (`disponibilidade.py` inalterado no delta).
- **Média (hora repetida do outono descartada)**, `src/dados/tratamento.py:68-71`, `:83-84`, `:106-108`, `:117`. As duas cópias da hora repetida eram descartadas (448 linhas do histórico e 896 da previsão), sem decisão de portão que mandasse. Estado declarado: corrigido na rev.1 (commits 0e78902 e b124418); a conciliação do "cerca de 448" foi refeita.

### C. Pendências para o portão humano (declaradas pelo próprio PR e pela verificação)

- **C1. Decisão 14 (truncar em zero `snowfall` e `total_precipitation` previstos).** Veja A/R3 acima: a aprovação humana não consta no diff. `docs/tratamento.md:161-162`; `hipoteses/decisoes.md` (seção "Decisões do portão").
- **C2. Divergência entre o código e a tabela do `CLAUDE.md`.** Histórico por `data_block_id` (rótulo) em vez da hora local das 10h de D-1; `hours_ahead` 23–46 no horário padrão em vez de 22–45; preço e gás "D-1" lidos como publicação em D-2 (a conferir). O `CLAUDE.md` não foi alterado. Fonte: `docs/tratamento.md:152-163` (pendências do portão), `agentes/registro/PR-02/verificacao.md` (achado 6 e "O que não consegui verificar"). Fora do escopo da verificação: se o mercado real publica no horário declarado, e se a convenção de fuso da previsão (EET/EEST e rodada às 23h UTC) é a verdadeira.
- **C3. Neve acumulada e H04.** O resultado da H04 usado como confirmado na decisão 10 não foi reexecutado com a truncagem (R3-4).
- **C4. Estado da árvore durante a verificação da rev.3.** `tests/funcionais/test_pr02_funcional.py` tinha modificação não commitada (+166 linhas, testes `test_r3_*`) às 23:02 UTC; 3 desses testes falhavam no repositório real. Depois veio o commit 92b7044 com esses testes. Árvore limpa no momento desta auditoria.

### D. Notas do QA (sem reprovação)

- Rev.2 (b789180): **achado de código**, `test_neve_acumulada_nao_e_negativa` falhou (180 condado-dias com neve acumulada entre −0,0019 e 0 cm, por `snowfall` previsto com ruído negativo). Resolvido na rev.3 pela decisão 14. Sem nova falha no QA da rev.3.
- Pico de ~3,8 GB de memória no pipeline sobre a previsão (3,4 M de linhas); pode pesar em CI pequeno.
- Pendências de leitura do `CLAUDE.md` (histórico por `data_block_id`, `hours_ahead` 22–45 vs 23–46, preço do dia D-1) seguem para o portão, como o próprio doc declara (ver C2).
- Rev.3: "sem novos achados"; a truncagem tem viés positivo pequeno por construção, já registrado na decisão 14.

### E. Divergências entre a descrição do programador e os registros

- A descrição (abaixo) foi escrita para a rev.1. Não reflete as rev.2 e rev.3 (decisão 14, `hora_repetida` nas tabelas por condado, testes funcionais, verificação da rev.3).
- "Testes: 271 passed, 3 xfailed": número da rev.1. Na rev.3 a verificação registra 324 passam e 3 xfail (PR-01), sem contar a falha de ambiente em cópia sem git.
- "a faixa `hours_ahead` 22–45 do CLAUDE.md não vale em 294 dias": a verificação corrige para 292 dias de horário padrão (achado 1, rev.1; medição na rev.2).
- "Riscos conhecidos" e "Notas para próximas tarefas" não citam a decisão 14 nem o commit 99ae8d3.

## Descrição do programador

Colada sem alteração de `/tmp/claude-0/s/444924167062/scratchpad/pr2.md`. Não foi reescrita. Ver a seção E acima sobre o que está desatualizado.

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
Ver a linha consolidada em `agentes/registro/uso_ia.csv` (PR-02) e as linhas de execução em `agentes/registro/uso_ia_execucoes.csv`. Todo o uso de tokens e de custo do PR-02 é estimado ou não medido; `pct_*` e `usd_*` ficam vazios.
