# Verificação — PR-02

Veredito: APROVADO COM RESSALVAS

Diff verificado: `git diff origin/main...origin/claude/compassionate-dirac-8j0pcq` (HEAD 97a6490), sem `agentes/registro/PR-02/verificacao.md`. Entradas: o diff, `agentes/registro/PR-02/tarefa.md`, `hipoteses/decisoes.md`, `hipoteses/resultados/` (H01, H03, H04, H11, H12, H13, H27) e o `CLAUDE.md`. Não li a descrição do PR nem a verificação anterior.

Resumo: nenhum achado crítico, alto ou médio. Comparei a função de disponibilidade com o `data_block_id` real em todos os 636 dias e não há divergência, nem vazamento. As contagens do `docs/tratamento.md` batem com os dados brutos, exceto uma (achado 1). Os seis achados são baixos: documentação imprecisa ou exagerada, um teste que confere artefatos em vez do código, e riscos para o PR-04.

## Achados
| # | Severidade (crítica/alta/média/baixa) | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| 1 | baixa | A — afirmações sem evidência | docs/tratamento.md:62-63 | A frase "em 294 dos 637 dias a faixa 22–45 deixaria de fora a hora das 23:00 de D e traria a das 23:00 de D-1 (32.928 linhas na previsão por condado, 112 estações × 294 dias)" está errada em dois pontos. (a) A conta vale para 292 dias, não 294. (b) 112 estações é a tabela por estação, não a tabela por condado. A frase também não cobre a véspera do outono (rodada das 02h com D = 30/10), em que 22–45 perde a hora 46 (23:00 de D). | Conferi em `forecast_weather.csv` bruto (`python -I`). Há 294 dias com rodada à 01h, em dois blocos: 2021-11-01 a 2022-03-27 e 2022-10-31 a 2023-03-26. Nas duas rodadas de 01h dos dias de primavera (27/03/2022 e 26/03/2023), D é dia de verão e 22–45 cai inteiro em D. Linhas de 22–45 fora de D nas rodadas de 01h: 32.704 por estação (112 × 292) e 4.672 em `previsao_condado` (16 × 292). A seleção por data no código está correta. O erro está só no texto. |
| 2 | baixa | A — afirmações sem evidência | docs/tratamento.md:123-124 | A "prova 2" afirma invariância "base a base, em 9 dias consecutivos de junho **e** num dia de inverno". Os testes não sustentam isso. A invariância base a base roda só em um dia de junho. No inverno ela cobre só o histórico. O teste de 9 dias confere só máximos, não invariância. | Em `tests/test_dados_disponibilidade.py`: `test_trocar_o_futuro_por_lixo_nao_muda_a_saida` (l.103) e `test_apagar_o_futuro_nao_muda_a_saida` usam só D = 2022-06-10. `test_nenhuma_base_passa_do_limite_em_nenhum_dia` (l.124-125) roda 9 dias, mas só compara máximos com o corte. `test_trocar_o_futuro_do_historico_por_lixo_no_inverno_nao_muda_a_saida` (l.208) cobre só `historico`. A função em si está correta: minha checagem contra o `data_block_id`, em todos os dias e bases, não achou divergência (ver abaixo). |
| 3 | baixa | A — afirmações sem evidência / evidência dos critérios de aceite | tests/test_dados_integracao.py:10-11 | Os testes de integração (528 nulos, 448 linhas, chaves únicas, blocos do histórico) leem os Parquet já gravados em `data/processado/`. O único `skip` é a ausência de `contagens.json`. Nada confere que os artefatos vieram da versão atual do código. Um `data/processado/` antigo passaria sem reexecutar o pipeline. | Hoje não há problema. Reexecutei o pipeline do HEAD no scratchpad: `contagens.json` saiu idêntico e as 9 tabelas comparadas deram `DataFrame.equals` = True contra `data/processado/`. O risco fica para revisões futuras. No CI, o teste sintético (`tests/test_dados_pipeline_sintetico.py`) cobre o código. |
| 4 | baixa | A — junções | src/dados/clima.py:70; src/dados/pipeline.py:49; src/dados/tratamento.py:92-93; docs/tratamento.md:46-48 | A orientação "quem junta com o alvo por hora local deve usar só `hora_repetida` = False" não serve para `historico_condado`, que não tem essa coluna. Nessa tabela, a hora repetida do outono tem 2 linhas por condado (`ocorrencia` 1 e 2). Uma junção por (county, datetime) no PR-04 duplica linhas do alvo se não filtrar `ocorrencia`. Exemplo: lag de 48 h do alvo de 01/11/2022 03:00 cai em 30/10/2022 03:00. O doc diz que "o histórico tem `ocorrencia` na chave", mas não diz qual ocorrência usar. Nenhuma junção deste PR duplica linhas. | Colunas de `historico_condado.parquet`: county, datetime, ocorrencia, ..., n_estacoes, media_nacional. `'hora_repetida' in columns` = False. São 32 linhas com `ocorrencia` = 2 (16 condados × 2 outonos: 2021-10-31 03:00 e 2022-10-30 03:00). |
| 5 | baixa | A — tratamentos (rastreabilidade) | src/dados/clima.py:3-6; docs/tratamento.md:77-78 (citado como "decisão 7 (H03)") | O condado 12 recebe a média nacional das 112 estações. O texto da decisão 7 é "sem vizinhos e sem média nacional". O código lê isso como "sem média nacional como atributo extra" e não cita a fonte da regra do condado 12. A regra é rastreável, mas a resultados que não são citados. | `hipoteses/decisoes.md`, seção 7. `hipoteses/resultados/H03-cobertura-espacial-clima.md:9` diz "Condado 12 (sem ponto) recebe a média nacional em todas". `hipoteses/resultados/H04-neve-paineis.md:52` diz "Condado 12 (sem estação) usa a média nacional". Nenhum dos dois é citado em `clima.py` nem em `docs/tratamento.md`. |
| 6 | baixa | A — vazamento temporal (leitura da tabela do CLAUDE.md) | src/dados/disponibilidade.py:9-10, 19-22; docs/tratamento.md:61-64, 114 | Duas leituras divergem da letra da tabela do `CLAUDE.md`, e a tabela não foi atualizada. (a) No histórico, "até D-1 às 10h" foi lido como rótulo UTC+3, ou seja, 09h local no horário padrão. (b) Na previsão, a seleção é pela data de `forecast_datetime`, o que dá `hours_ahead` 23–46 no horário padrão. O `CLAUDE.md` diz 22–45. As duas leituras são as corretas segundo o `data_block_id` e não vazam. Mas o próprio doc deixa a confirmação para o portão, e a regra do projeto e o código ficam diferentes até lá. | Script próprio sobre as tabelas tratadas, de 2021-09-03 a 2023-05-31. Comparei `disponivel_para(D)` com o critério do `data_block_id`: alvo ≤ bloco(D) − 2; cliente, preços, gás e histórico ≤ bloco(D). Resultado: 0 divergências em contagem e em bloco máximo. Previsão: a máscara `previsao_da_vespera` é idêntica a `data_block_id == bloco do dia previsto` nas 3.424.512 linhas. Em dias de troca, 25 e 23 horas por estação, como esperado. |

## Cobertura do checklist

### Checklist A
| Item | Situação | Como |
|---|---|---|
| Vazamento temporal | verificado, sem vazamento | Comparei `disponivel_para` com o `data_block_id` real em todos os 636 dias, para alvo, cliente, preços, gás e histórico: 0 divergências. A previsão bate linha a linha. No bruto: histórico com bloco = rótulo de D-2 11h a D-1 10h nas 1.710.802 linhas; preços e gás com bloco = forecast_date + 1; cliente com bloco = date + 2; previsão com bloco = dia da origem + 1. Neve: troquei por lixo, com dados reais, o histórico posterior ao corte e as rodadas que não são a de D-1, em 5 dias (inverno, outono, primavera): a linha de D não mudou. Mutação: voltei o corte do histórico para 10h local e 14 testes falham, como o doc afirma. Calendário: só usa o feriado de D+1, conhecido de antemão. |
| Vazamento na validação | não aplicável | O PR não tem divisão treino/validação nem ajuste estatístico (normalização, encoding ou seleção). A validação é do PR-03. |
| Junções | verificado | Há duas junções estação → condado, por `clima.juntar` com `validate="m:1"` e conferência do número de linhas. A neve usa `validate="1:1"`. Coordenadas arredondadas: 13 de 49 estações casam sem arredondar e as 49 casam arredondando, o que confirma o doc. Previsão sem chave (lat, lon, origin, hours_ahead) repetida. As 896 linhas de `forecast_datetime` repetido na rodada são da hora do outono (4 rodadas). As chaves das tabelas gravadas são únicas (testes). Ressalva para o PR-04 no achado 4. |
| Cálculos | verificado (parcial) | Não há métrica nem conversão kWh × €/MWh neste PR. Neve prevista: m de água × 1000 = cm de neve na razão 10:1, como na H04. Contagens que conferi no bruto: 528 nulos por dia (126/134/136/132, todos às 03h); 790.274 deslocadas (790.270 entre as linhas gravadas, porque a contagem é feita antes do descarte das 4 duplicatas); 448 linhas de hora repetida no histórico e 896 na previsão; 4 duplicatas brutas (2022-11-12 15:00, 57,6/23,2 e 57,6/24,2, 526 contra 0 de radiação); negativos 61.559 e 41.682 (mínimo −0,77); 2 nulos de radiação; 1.926.288 e 962.323 linhas sem condado; 21 feriados e 21 vésperas; 244.400 e 489.216 linhas nas tabelas por condado; 32 condado-dias com 23 e 32 com 25 horas na neve; 49,4% com neve. Exceção: achado 1. |
| Afirmações sem evidência | verificado | Achados 1 e 2. Também conferi a afirmação "14 testes falham" (confirmada por mutação), "bate 100% com o data_block_id" (confirmada) e "radiação negativa só na previsão" (o histórico tem 0 negativos). |
| Tratamentos | verificado | Descarte dos nulos: decisão 3. Preço +1 h: decisão 3 com a atualização da H27, reaproveitando `src/enefit/tratamento_precos.py` com a guarda de premissa. Histórico UTC+3 para Tallinn: decisão 1. Truncamento da radiação: decisão 2. Feriados com a versão registrada: decisão 9. Neve: decisão 10, com diferenças documentadas em relação à H04. Hora repetida mantida e sinalizada: decisão 1 ("não descarta nenhum registro"). As 4 duplicatas brutas são descartadas sem decisão de portão, mas estão documentadas e contadas e são estações sem condado, então nenhum condado fica sem hora. A rastreabilidade do condado 12 está no achado 5. |

### Checklist B
| Item | Situação | Como |
|---|---|---|
| Segredos | verificado | Busquei no diff token, secret, senha, api_key, string de conexão, KAGGLE e Neon: nada. O diff não tem arquivo `.env`. |
| `.env` e `data/` no `.gitignore` | verificado | O `.gitignore` não foi alterado e mantém `data/`, `.env`, `*.csv` (com exceção de `agentes/registro/*.csv`) e `*.parquet`. Nenhum arquivo de `data/` nem `.parquet` nos commits do PR. |
| SQL parametrizado | não aplicável | O PR não tem banco nem SQL. |
| Entradas de API/painel | não aplicável | O PR não tem API nem painel. A única entrada é a CLI local `--entrada`/`--saida`, operada pelo próprio usuário, e a leitura usa nomes de arquivo fixos. |
| Dependências novas | verificado | `numpy`, `pyarrow` e `holidays==0.111` (versão exigida pela decisão 9), todas do PyPI e de origem conhecida. `pandas>=2.2,<4`: rodei os testes do PR num venv com pandas 2.2.3 e numpy 2.0.2, e os 78 passaram, então o piso declarado vale. |
| Comandos a partir de conteúdo externo | verificado | Sem `subprocess`, `os.system`, `eval`, `exec` nem `pickle` (bandit sem achados em `src/dados`). |
| Banco com usuário somente leitura | não aplicável | O PR não conecta a banco. |
| Caminhos `../` | não aplicável | Não há caminho vindo de entrada externa (ver a linha das entradas de API/painel). |
| Sem variável de ambiente / credencial inválida | não aplicável | O PR não usa variável de ambiente. Sem os dados, `leitura.ler` para com `FileNotFoundError` e uma mensagem clara. |
| Docker / GitHub Actions | não aplicável | O PR não altera esses arquivos. |
| `.claude/agents/` | não aplicável | O PR não altera esses arquivos. |
| pip-audit e bandit | verificado | `pip-audit -r requirements.txt` e `-r requirements-dev.txt`: nenhuma vulnerabilidade conhecida. `bandit -r src/dados`: nenhum achado (448 linhas). `bandit tests/test_dados_*.py`: 142 B101 (uso de `assert`), esperado em testes e sem relevância. |

Testes: `pytest` no repositório deu 271 passed e 3 xfailed. Os 3 xfail são de `tests/funcionais/test_pr01_funcional.py`, do PR-01, fora deste diff. Reexecutei o pipeline do HEAD no scratchpad em cerca de 28 s, com contagens idênticas às do doc, exceto o achado 1.

Conteúdo externo: li os CSVs só como dados (`python -I`, a partir do scratchpad). Não encontrei instrução dirigida a agentes.

## Itens do checklist não aplicáveis
- A: vazamento na validação (não há divisão nem ajuste); métricas de erro e conversão de unidades monetárias (não há).
- B: SQL; validação de entradas de API e painel; banco com usuário somente leitura; caminhos `../` de entrada externa; variáveis de ambiente e credenciais; Docker e Actions; `.claude/agents/`.

## O que não consegui verificar e por quê
- Se os dias "D-1" de preços e gás (preço do dia D-1, publicado em D-2) e o horário de publicação do leilão (cerca de 13h CET de D-1, citado no doc) correspondem ao mercado real. Seria fonte externa, fora da revisão estática. Contra o `data_block_id` a leitura está correta.
- Se a convenção de fuso da previsão (hora local EET/EEST e rodada às 23h UTC) é a verdadeira. Aceitei a H27 e a decisão 1 como entrada. Não refiz esse teste.
- Compatibilidade com pyarrow e holidays fora das versões instaladas (pyarrow 26.0.1 e holidays 0.111). Testei só o piso do pandas.

## Revisão 2 — verificação do delta (de0c5cf..HEAD)

Escopo: só o delta `git diff de0c5cf..origin/claude/compassionate-dirac-8j0pcq` (HEAD b789180; commits b124418, f851d73, 3fa7141, b789180). O contexto ao redor (`src/dados/`, `tests/`, `docs/tratamento.md`) foi lido, mas só o que o delta muda foi julgado. A descrição do PR e as seções anteriores deste arquivo não foram lidas.

Veredito do delta: **APROVADO COM RESSALVAS** (nenhum achado crítico, alto ou médio; 6 baixos).

### O que foi executado

- `PYTHONPATH=src python -m dados.pipeline --entrada data/extraido --saida <scratchpad>/saida_rev2` (processo separado): saída concluída; o `contagens.json` novo é idêntico ao de `data/processado/`, inclusive `codigo.sha256` = `37129c80…769b`, que é o `hash_do_codigo()` do HEAD.
- `pytest --ignore=tests/funcionais/test_pr02_funcional.py`: 284 passed, 3 xfailed (os 3 xfail são de `tests/funcionais/test_pr01_funcional.py`, fora do delta).
- `bandit -r src/dados` (venv temporário): nenhum achado (465 linhas).
- `pip-audit -r requirements.txt` (venv temporário): nenhuma vulnerabilidade conhecida. O delta não muda `requirements.txt`.
- Leituras da saída gravada com `python -I` e scripts no scratchpad.

### Conferências que sustentam o veredito

1. **`hora_repetida` nas tabelas por condado (dados reais).** `historico_condado`: 64 linhas com `hora_repetida`, só em 2021-10-31 03:00 e 2022-10-30 03:00 (16 condados × 2 ocorrências × 2 outonos, o 12 incluído); 32 chaves (condado, `datetime`) repetidas na tabela inteira e 0 entre as linhas com `hora_repetida` = False. `previsao_condado`: 128 linhas (8 por condado: 2 outonos × 2 cópias × 2 rodadas), as mesmas duas horas; 64 chaves (condado, `origin_datetime`, `forecast_datetime`) repetidas na tabela inteira e 0 com o filtro. Junção do alvo (2.017.824 linhas) com `historico_condado` filtrado por condado e `datetime`, `validate="m:1"`: 2.017.824 linhas. Junção do alvo com a rodada de D-1 de `previsao_condado` filtrada: 2.017.824 linhas, `validate="m:1"` ok. Nenhuma linha duplicada.
2. **`hours_ahead` 22–45 (docs/tratamento.md:62-67).** Medido em `previsao_condado` (condado 0), 637 dias com rodada de D-1: 341 certos, 296 errados. Detalhe: 290 dias com rodada à 01:00 + 2 dias (2021-11-01 e 2022-10-31, rodada às 02:00 do dia da troca) trazem a hora 22 e perdem a 46 (292 dias de horário padrão); 2 de primavera (2022-03-27, 2023-03-26) só trazem a 22; 2 de outono (2021-10-31, 2022-10-30) só perdem a 46. Total por estação: 294 a mais e 294 a menos; na tabela por estação (`previsao`), 32.928 a mais e 32.928 a menos. Todos os números do texto batem. `origin_datetime`: 01:00 em 1.580.544 linhas, 02:00 em 1.843.968, como escrito.
3. **`test_a_saida_gravada_e_do_codigo_atual`.** Numa cópia temporária (`git archive HEAD src tests`, com `data/processado` por link simbólico), acrescentar 1 byte a `src/dados/fuso.py` faz o teste falhar; restaurado, passa. O teste detecta saída velha produzida por outra versão do código.
4. **Invariância parametrizada (tests/test_dados_disponibilidade.py:104-128).** Mutações em `disponibilidade.py` na mesma cópia temporária, cada uma reprovada pelos testes do delta:
   - corte do histórico pela hora local em D-1 10h (o erro antigo): falham `test_trocar_o_futuro_por_lixo_nao_muda_a_saida[2022-01-15-…-historico]` e o controle de janeiro (o caso de junho passa, como esperado: no verão hora local = rótulo);
   - alvo `< D`, cliente `<= D-1`, preços/gás `<= D`, gás sozinho `<= D`, previsão de qualquer rodada, previsão só da rodada de D, neve `<= D+1`: em cada uma falham os casos de junho e de janeiro da base mutada e o controle;
   - calendário `<= D+1`: falham os dois casos da invariância de calendário (o controle não cobre o calendário; ver itens fora do delta).
   No conjunto `tests/test_dados_*.py`, a mutação do corte do histórico derruba 15 testes: os 14 comportamentais citados em docs/tratamento.md:139 mais o novo teste do hash.
5. **Vazamento temporal.** `git diff de0c5cf..HEAD -- src/dados/disponibilidade.py` vem vazio: nenhuma regra de `disponivel_para` mudou. Os testes alterados usam `disp.ultimo_rotulo_historico(dia)` e `datetime_rotulo`, que é a regra pelo `data_block_id`.
6. **Citações do condado 12.** H04, `hipoteses/resultados/H04-neve-paineis.md:52`: "Condado 12 (sem estação) usa a média nacional de temperatura e de neve observada." Existe (a citação omite o parêntese). H03: ver achado 2. A versão C de +2,24% está em `H03-cobertura-espacial-clima.md:18,21`.

### Achados

| # | Severidade | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| R2-1 | baixa | A — Junções / Afirmações | docs/tratamento.md:47-50; src/dados/clima.py:59-62 (docstring de `clima_por_condado`) | A orientação "use só `hora_repetida` = False … nenhuma linha de treino fica sem par" vale para junções na mesma hora. Com o alvo real, a junção sem filtro também não duplica nada, porque a hora repetida do alvo já foi descartada; logo, a frase "sem ela a junção por condado e hora duplicaria linhas" não se aplica ao alvo. O risco real está nas junções defasadas (lags de 48 h e 168 h do PR-04): uma linha do alvo cujo lag cai na hora repetida fica **sem par** com o filtro e **duplicada** sem ele. O documento não avisa disso. | Alvo × `historico_condado` sem filtro: 2.017.824 → 2.017.824 (0 extras); o mesmo com a previsão. Linhas do alvo cujo lag de 48 h cai em 03:00 de outono: 126 (2021-11-02 03:00) + 138 (2022-11-01 03:00); lag de 168 h: 126 (2021-11-07) + 138 (2022-11-06). |
| R2-2 | baixa | A — Afirmações | docs/tratamento.md:83; src/dados/clima.py:6-7 | Entre aspas, como citação da H03: "condado 12 recebe a média nacional em todas as versões". A frase não existe literalmente. O conteúdo é fiel, mas as aspas atribuem a frase ao documento. | `H03-cobertura-espacial-clima.md:9`: "Condado 12 (sem ponto) recebe a média nacional em todas."; linha 23: "(sem ponto, média nacional em todas as versões)". |
| R2-3 | baixa | A — Tratamentos / Afirmações | docs/tratamento.md:84-86; src/dados/clima.py:8-9 | Ler a decisão 7 ("sem vizinhos e sem média nacional") como recusa só da média nacional como atributo **adicional** é uma interpretação de uma decisão humana do portão. É plausível: a H04, confirmada na decisão 10, usa a média nacional no condado 12. Mas o texto da decisão não diz isso, e o item não está em "Pendências para o portão". | `hipoteses/decisoes.md`, decisão 7: "sem vizinhos e sem média nacional". Seção "Pendências para o portão" (docs/tratamento.md:152-163): itens 1 a 3, nenhum sobre o condado 12. |
| R2-4 | baixa | A — Afirmações | docs/tratamento.md:154 | O texto diz "O PR segue duas leituras" e lista três itens (histórico, `hours_ahead`, preços e gás). | docs/tratamento.md:154 e os itens 1, 2 e 3 logo abaixo. |
| R2-5 | baixa | A — Afirmações | docs/tratamento.md:68 | "A verificação independente citou 292 dias: é o número só dos dias de horário padrão." A frase remete a um documento externo, sem caminho nem link, e só faz sentido com esse contexto. Não foi conferida: a instrução foi não ler `verificacao.md`. O número 292 está certo como contagem de dias de horário padrão (item 2 acima). | docs/tratamento.md:68; medição no item 2 das conferências. |
| R2-6 | baixa | A — Afirmações (alcance da prova) | src/dados/pipeline.py:29-34; docs/tratamento.md:13-14 e 149-150 | `hash_do_codigo` cobre só `src/dados/*.py` (nome e bytes, primeiro nível). Uma saída gerada com o mesmo código a partir de outra entrada (`data/extraido` diferente) ou com outra versão de pandas/pyarrow/holidays passa no teste. O texto restringe a garantia à "outra versão do código", o que é verdade, mas "uma saída velha não passa em silêncio" pode ser lido de forma mais ampla. | `pipeline.py:32`: `for arq in sorted(Path(__file__).parent.glob("*.py"))`. Num subdiretório `src/dados/sub/novo.py` criado na cópia temporária, o teste continuou passando (hoje não existem subpacotes, então o efeito prático é nulo). |

### Itens do checklist fora do delta

- A — Vazamento na validação (sem validação neste PR; PR-03).
- A — Cálculos de métrica e unidades (o delta não mexe em métricas nem preços).
- B — `.gitignore`: o delta não o altera; `data/` e `.env` continuam nas linhas 1 e 2; `git ls-files data` vem vazio.
- B — SQL, API/painel, usuário somente leitura, caminhos `../`, variáveis de ambiente, Docker, GitHub Actions, `.claude/agents/`: o delta não toca em nada disso.
- B — Dependências novas: nenhuma (`hashlib` é da biblioteca padrão); `requirements.txt` fora do delta.
- B — Segredos: busca no diff por token/senha/password/secret/postgres:// /api_key/neon sem ocorrências; a linha nova do CSV de uso de IA não traz segredo.
- B — Execução de comando a partir de entrada externa: o delta não tem nenhuma.

### O que não consegui verificar e por quê

- A afirmação de docs/tratamento.md:68 sobre o que a verificação anterior citou: exigiria ler `verificacao.md`, e a instrução foi não ler (achado R2-5).
- O teste de controle `test_o_lixo_so_aparece_se_a_funcao_vazar` não cobre o calendário (o lixo é `feriado = True`, indistinguível de um feriado real). A mutação do calendário é pega pela invariância, não pelo controle. Não é achado: o texto em docs/tratamento.md:131-132 não diz que o controle cobre as 8 bases.
- A seleção sintética da previsão em janeiro usa rodadas às 02:00 (no dado real é 01:00 no inverno). Como a seleção é pela data de `forecast_datetime`, isso não muda o resultado, mas o caso de janeiro não reproduz o relógio real da rodada.

## Revisão 3 — verificação do delta (7569f79..HEAD)

HEAD verificado: `f48605a` (`origin/claude/compassionate-dirac-8j0pcq`). Delta: 4 commits, 7 arquivos (`src/dados/tratamento.py`, 3 arquivos de teste, `docs/tratamento.md`, `hipoteses/decisoes.md`, `uso_ia_execucoes.csv`).

Veredito do delta: APROVADO COM RESSALVAS

O que foi conferido e bateu:

- **Números da decisão 14 e do doc, recalculados do CSV bruto** (`python -I`, rodando do scratchpad): `snowfall` com 36.466 negativos, mínimo −3,8147e-6 m; `total_precipitation` com 79.808, mínimo −1,529e-5 m; 3.424.512 linhas. Radiação: 61.559 e 41.682 (não mudou). Histórico bruto (1.710.802 linhas): 0 negativos em `snowfall`, `rain` e radiações.
- **Pipeline do HEAD rodado no scratchpad em processo separado:** `contagens.json` igual ao de `data/processado/`, os 10 Parquet com sha256 igual e `sha256` do código `0732db4e…`. O pipeline de `7569f79` também foi rodado (código extraído com `git archive`) e as duas saídas foram comparadas: neve com 180 condado-dias negativos antes (mínimo −0,0019073 cm) e 0 depois; **0 `com_neve` diferentes** em 10.192; valor contínuo muda em **2.815** condado-dias (tanto com `> 1e-12` quanto com `> 0`); desvio máximo **0,0022787 cm**; `neve_obs_cm` idêntico; `com_neve` de nov–mar 49,42% antes e depois. `previsao_condado`: antes 4.057 `snowfall` e 7.691 `total_precipitation` negativos, depois mínimo 0; as demais colunas são idênticas. `alvo`, `cliente`, `precos`, `gas`, `historico`, `historico_condado` e `calendario` são idênticos (`DataFrame.equals`).
- **A truncagem vem antes da média por condado:** o `clip` está em `tratar_previsao` (`tratamento.py:141-143`), e `pipeline.py:63-67` chama `tratar_previsao` antes de `clima_por_condado`. O `clip(lower=0)` é por linha, sem janela nem agregação, então não usa informação posterior ao corte.
- **Vazamento temporal:** o delta não toca `disponibilidade.py`, `neve.py`, `clima.py` nem `pipeline.py`. Nenhuma regra de `disponivel_para` muda.
- **Registro do teste vermelho:** `tests/funcionais/test_pr02_funcional.py` é idêntico entre `7569f79` e `HEAD` (diff vazio). O commit `7569f79` ("QA funcional ... com um teste que falha de propósito") traz `test_neve_acumulada_nao_e_negativa` sem `xfail` (linha 291). Ele passa no HEAD. Os itens 1 e 3 da seção descrevem fielmente o que aconteceu.
- **Mutações** (cópias em `/tmp/claude-0/s/444924167062/scratchpad/rev3/m1` e `m2`). M1 é não truncar `snowfall`/`total_precipitation`. M2 é tirá-las de `tratar_previsao` e truncar só depois da média, em `pipeline.py`. As duas reprovam em `test_previsao_trunca_neve_e_precipitacao_negativas_em_zero_e_nao_mexe_nos_positivos`, `test_media_por_condado_da_neve_prevista_nao_fica_negativa_depois_da_truncagem` e `test_a_saida_gravada_e_do_codigo_atual` (sha256). Nas duas, `test_truncar_a_neve_prevista_nao_muda_com_neve_e_o_desvio_e_minimo` **passa** (achado 1).
- **pytest** numa cópia limpa do HEAD (`git archive f48605a`, com link para `data/`): 324 passam, 3 xfail (PR-01, já conhecidos), 1 falha. A falha é `test_c4_nenhum_arquivo_de_data_no_git`, porque a cópia não é repositório git (`git ls-files` devolve 128). No repositório real esse teste passa.
- **bandit 1.9.4** `-r src/dados`: nenhum achado (470 linhas). **pip-audit 2.10.1** `-r requirements.txt` (venv temporário): nenhuma vulnerabilidade conhecida. O delta não mexe em `requirements*.txt` nem no `.gitignore` (`data/` e `.env` continuam lá). Não há segredo no diff.

### Achados

| # | Severidade | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| R3-1 | baixa | A — afirmações sem evidência | `docs/tratamento.md:166`; `tests/test_dados_integracao.py:75-98` | O doc diz "Se os dados ou o tratamento mudarem, esse teste falha", mas o teste de evidência não chama `tratar_previsao`: ele refaz o `clip` dentro do próprio teste (`prev["snowfall"].clip(lower=0)`) e compara as duas versões. Ele prova a evidência da decisão (180 → 0, nenhum `com_neve` muda, desvio < 0,003, 2.815), mas não protege o tratamento. A proteção existe por outros testes, e a frase está errada nesse ponto. | Com M1 (sem truncar) e M2 (truncar depois da média), `test_truncar_a_neve_prevista_nao_muda_com_neve_e_o_desvio_e_minimo` passa. As mutações reprovam só nos 2 testes unitários e no do sha256. |
| R3-2 | baixa | A — cálculos/testes | `tests/test_dados_tratamento.py:134-143`; `docs/tratamento.md:167` | O teste da média por condado só exige `>= 0`. Com os valores usados (−3,8e-6 e 0), truncar depois da média também dá 0, então ele não distingue "antes" de "depois" da média. Em M2 ele falhou só porque chama `clima_por_condado` direto e não passa pelo `pipeline.py`, onde estava a mutação. A ordem fica garantida pelo teste unitário de `tratar_previsao` mais a ordem em `pipeline.py:63-67`, não por este teste. Falta um caso em que a ordem muda o resultado (ex.: −1 e 3: antes 1,5; depois 1,0). | Conta: média(−3,8e-6, 0) = −1,9e-6, que truncada dá 0, e o teste passa nos dois casos. Leitura do teste. |
| R3-3 | baixa | A — afirmações sem evidência | `hipoteses/decisoes.md:119`; `src/dados/tratamento.py:128` | "O histórico não tem nenhum negativo" / "não tem valores negativos" é literalmente falso. O contexto indica precipitação e neve, e nessas colunas é verdade. | `historical_weather.csv`: 424.553 negativos em `temperature` e 674.838 em `dewpoint` (físicos); 0 em `snowfall`, `rain`, `shortwave_radiation`, `direct_solar_radiation`, `diffuse_radiation`. |
| R3-4 | baixa | A — afirmações sem evidência | `hipoteses/decisoes.md:121` | "o resultado da H04 (razão 3,97 e ganho de 5,39%) não é afetado pelo atributo binário" foi medido com a definição do pipeline (`neve.py`), que difere da usada no script da H04 (`neve.py:14-19`: corte às 10h locais, dias de troca de horário). Não há medida na definição da H04. É plausível (desvio máximo de 0,0023 cm), mas é inferência. A ressalva da própria decisão (o PR-04 roda com e sem truncagem) cobre o risco. | 0 `com_neve` diferentes na comparação entre os pipelines de `7569f79` e `f48605a`. 17 condado-dias têm neve acumulada entre 0,99 e 1,01 cm na definição do pipeline. Nenhum script da H04 foi reexecutado no delta. |

Nenhum achado crítico, alto ou médio.

### Itens do checklist fora do delta

- A — Vazamento na validação (não há validação no PR-02); junções com chave de `data_block_id`, condado, `is_business` ou `product_type` (o delta não muda junções; tabelas idênticas, ver acima); MAE e erro em € (sem métrica no delta).
- B — SQL, entradas de API e painel, usuário somente leitura do banco, caminhos vindos de entrada, variáveis de ambiente e credenciais, Docker, GitHub Actions, `.claude/agents/`, dependências novas (nenhuma): o delta não toca nada disso.

### O que não consegui verificar e por quê

- **Aprovação humana da decisão 14 no portão.** `docs/tratamento.md:161-162` diz "O portão escolheu", e `decisoes.md` registra a decisão sob "Decisões do portão". O diff não traz evidência dessa aprovação (assinatura, data, revisor). Isso cabe ao portão confirmar.
- **Efeito da truncagem na definição de neve do script da H04** (achado R3-4): exigiria reexecutar a H04, fora do escopo de uma verificação de delta.
- **Observação sobre o estado da árvore de trabalho:** durante a verificação, `tests/funcionais/test_pr02_funcional.py` tinha uma modificação **não commitada** (+166 linhas, testes `test_r3_*`, gravada às 23:02 UTC, provavelmente de outra execução em andamento). Rodando no repositório real, 3 desses testes falham, um deles porque espera "2.814" em `decisoes.md`. Esse arquivo não faz parte do delta e julguei o HEAD commitado numa cópia limpa. A comparação direta entre as saídas dos pipelines de `7569f79` e `f48605a` dá 2.815 condado-dias alterados, com limiar `> 1e-12` e também `> 0`. A diferença de 1 parece vir da reconstrução aproximada em ponto flutuante feita nesse teste não commitado, não confirmei.
- Tokens e custo desta execução: não medidos.

## Revisão 4 — verificação do delta (f48605a..HEAD)

HEAD verificado: `97cffb0` (`origin/claude/compassionate-dirac-8j0pcq`, árvore limpa). Delta pela primeira parentela: `92b7044` (registros da rev.3 e os testes `test_r3_*` do QA), `99ae8d3` (ajustes pós-verificação da rev.3), `7e9ebb8` (relatório da auditoria) e o merge `97cffb0` (pais `7e9ebb8` e `4daba38` = `origin/main`, com o PR-03). Do merge, conferi só o que toca o PR-02. O código do PR-03 não foi reverificado.

Veredito do delta: **APROVADO COM RESSALVAS** (nenhum achado crítico ou alto; 2 médios e 5 baixos). Para deixar o PR limpo antes do auditor, corrija os achados R4-1, R4-2 e R4-3. Isso exige nova etapa de verificação e de QA depois do commit (ver a nota de ordem no fim).

O que foi conferido e bateu:

- **O merge não perdeu linhas dos CSVs de uso de IA.** `uso_ia_execucoes.csv`: base comum `8470653` com 46 linhas, lado do PR-02 (`7e9ebb8`) com 58 (+12), `main` (`4daba38`) com 59 (+13), HEAD com 71 = 46 + 12 + 13. Com `comm` sobre as linhas ordenadas, nenhuma linha de nenhum dos dois pais falta no HEAD e nenhuma linha nova aparece. `uso_ia.csv`: 2, 3, 3 e 4 linhas, também sem perda.
- **`requirements.txt`:** a `main` trazia `pandas>=2.2`, `pytest>=8` e `pyarrow>=15`. O HEAD mantém as linhas do PR-02 e contém as três (`pandas>=2.2,<4` satisfaz `>=2.2`). `requirements-dev.txt` e `.gitignore` não mudam (`data/` e `.env` nas linhas 1 e 2).
- **`hipoteses/decisoes.md`:** `git diff 4daba38 HEAD` só acrescenta linhas, sem remover nada da `main`. A 14 é a H15 (linha 103), e a truncagem virou a 15 (linha 111, sob "Decisões do portão — achado do QA do PR-02"). `git diff 7e9ebb8 HEAD` remove só o antigo título `## 14.` da truncagem.
- **Arquivos do PR-03 idênticos aos da `main`:** `git diff 4daba38 HEAD` vazio em `src/validacao`, `tests/validacao`, `tests/funcionais/test_pr03_funcional.py`, `resultados`, `agentes/registro/PR-03`, `src/enefit` e `scripts`. Nenhum teste do PR-03 lê `decisoes.md`.
- **Renumeração 14 → 15 aplicada em:** `src/dados/tratamento.py:14` e `:126`, `tests/test_dados_integracao.py:76`, `docs/tratamento.md:79`, `:82`, `:164` e `:192`. Exceções nos achados R4-1 e R4-3.
- **As saídas do pipeline não mudam.** `git diff f48605a HEAD -- src/` muda só três linhas de comentário e docstring em `src/dados/tratamento.py`, e nada em `src/enefit`. Rodei o pipeline do HEAD (`git archive HEAD`, `python -I`, saída no scratchpad `rev4/saida`): `contagens.json` saiu **byte a byte igual** ao de `data/processado/`, os 10 Parquet saíram com sha256 igual, e o `sha256` do código é `408b7be0…`, igual ao gravado. Contagens: negativos truncados 61.559, 41.682, 36.466 e 79.808; previsão com 3.424.512 linhas, 896 de hora repetida e 448 chaves; neve com 10.192 linhas e 49,4%; calendário com 637 dias e 21 feriados.
- **pytest no repositório real:** 458 passam e 3 xfail (PR-01, já conhecidos), em 4 min 46 s. Os testes `test_r3_*` de `92b7044` passam, e o `2.814` citado na observação da rev.3 já aparece como `2815` (`test_pr02_funcional.py:645`).
- **Mutação do novo teste (R3-2), em cópias no scratchpad `rev4/m1` e `rev4/m2`.** M1 tira `snowfall` e `total_precipitation` de `COLUNAS_TRUNCADAS_EM_ZERO`. M2 faz o mesmo e trunca depois da média, dentro de `clima_por_condado`. Nas duas, `test_media_por_condado_da_neve_prevista_so_fica_correta_se_a_truncagem_vem_antes_da_media` falha. Em M2 a falha está no `== 1.5`, com 1.0 obtido, ou seja, o teste agora distingue antes de depois da média. Na cópia sem mutação, os 26 testes de `test_dados_tratamento.py` passam.
- **R2-1 (texto do doc):** conferi nos dados os 264 do aviso de `docs/tratamento.md:49-52`. Linhas do alvo cujo lag cai em 03:00 de outono: 48 h, 126 (2021-11-02) + 138 (2022-11-01) = 264; 168 h, 126 (2021-11-07) + 138 (2022-11-06) = 264. O número vale por lag.
- **bandit 1.9.4** `-r src/dados`: nenhum achado. **pip-audit 2.10.1** `-r requirements.txt -r requirements-dev.txt` (venv no scratchpad): nenhuma vulnerabilidade conhecida. Nenhum segredo no diff (busquei password, secret, token, api_key, `postgres://` e `KAGGLE_KEY`; só aparece texto de relatório).

**Situação das correções declaradas em `99ae8d3`:**

| Item | Situação | Onde |
|---|---|---|
| R2-1 | parcial | `docs/tratamento.md:49-52` traz o aviso dos lags, com o número certo (264 por lag). A docstring de `src/dados/clima.py:59-61`, citada no mesmo achado, segue sem o aviso (achado R4-5). |
| R2-2 | parcial | `docs/tratamento.md:89-90` tirou as aspas e cita arquivo e linha, que conferem (H03 linhas 9 e 23, H04 linha 52). `src/dados/clima.py:6-8`, citado no mesmo achado, mantém entre aspas frases que não existem literalmente (achado R4-5). |
| R2-3 | aplicada | `docs/tratamento.md:188-189`, pendência 4. |
| R2-4 | aplicada | `docs/tratamento.md:178`: "três leituras", itens 1 a 3. Os itens 4 e 5 ficam sob outro título. |
| R2-5 | aplicada, com referência imprecisa | `docs/tratamento.md:70` (achado R4-4). |
| R3-1 | aplicada | `docs/tratamento.md:166-172`. |
| R3-2 | aplicada e confirmada por mutação | `tests/test_dados_tratamento.py:134-143`. |
| R3-3 | aplicada | `hipoteses/decisoes.md:125`; `src/dados/tratamento.py:128`. |
| R3-4 | aplicada | `hipoteses/decisoes.md:127`: "é uma inferência, que o PR-04 confirma". |

### Achados

| # | Severidade | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| R4-1 | média | A — afirmações sem evidência (teste) | `tests/funcionais/test_pr02_funcional.py:667`; também `:506` (comentário) e `:652` (nome do teste) | A renumeração não chegou ao teste funcional. `assert "## 14." in dec` agora casa com o título da decisão 14 da `main` (H15, picos de preço), não com a truncagem. O teste passa pelo motivo errado: se o título `## 15.` da truncagem sumir, ele continua verde. O comentário da linha 506 ("Revisão 3 (decisão 14)") e o nome `test_r3_e_decisao_14_e_doc_batem_com_os_numeros_medidos` também apontam para o número antigo. Este arquivo é teste, não registro histórico, então não entra na exceção da mensagem do merge ("os registros históricos do PR-02 mantêm o número antigo"). | `hipoteses/decisoes.md:103`: `## 14. H15 confirmada — os picos de preço…`; `:111`: `## 15. Truncar em zero o snowfall…`. `com_neve` só aparece nas linhas 123 e 127, dentro da 15. `git grep "## 14\."` no HEAD fora de `agentes/registro`: só `decisoes.md:103` e `test_pr02_funcional.py:667`. |
| R4-2 | média | Processo — uso de IA (`CLAUDE.md`, "Uso de IA") | `agentes/registro/uso_ia_execucoes.csv` | A execução que fez o merge `97cffb0` (resolução de conflitos e renumeração em 4 arquivos, commit coassinado por Claude Sonnet 5.5) não tem linha no CSV. O HEAD tem exatamente a união das linhas dos dois pais, sem nenhuma nova. A última linha do PR-02 é a do programador de `99ae8d3`. | Contagem: 46 + 12 + 13 = 71 linhas no HEAD; `comm -13` da união dos pais contra o HEAD é vazio. |
| R4-3 | baixa | A — afirmações sem evidência (referência) | `docs/tratamento.md:25`, última coluna da linha de `previsao` | A tabela-resumo ainda diz "decisões 2 (H13) e 14; H27" para a truncagem de neve e precipitação. Deveria ser 15. A 14 agora é a dos picos de preço. | `git show f48605a:docs/tratamento.md`, linha 25: o mesmo texto, que o merge não renumerou. |
| R4-4 | baixa | A — afirmações sem evidência (referência) | `docs/tratamento.md:70` | O texto aponta "`agentes/registro/PR-02/verificacao.md`, achado 4 da revisão 1" como a fonte dos 294 dias. No arquivo atual, o achado 4 do topo fala de `hora_repetida`/`historico_condado`, e o achado 1 é que corrige 294 para 292. Os 294 só existem no achado 4 da **primeira** verificação (`fe0bd18`, anterior à revisão 1), que foi sobrescrita. Quem abre o arquivo não acha a citação. A conta em si está certa. | `git show fe0bd18:agentes/registro/PR-02/verificacao.md`, linha 19: "também não vale nesses 294 dias". `verificacao.md:12` (achado 1 atual): "A conta vale para 292 dias, não 294". `verificacao.md:15` (achado 4 atual): `hora_repetida`. |
| R4-5 | baixa | A — afirmações sem evidência / junções | `src/dados/clima.py:6-8` e `:59-61` | R2-2 e R2-1 foram corrigidos só em `docs/tratamento.md`. Os dois achados também citavam `clima.py`. O módulo ainda põe entre aspas, como citação da H03 e da H04, frases que não existem literalmente nesses arquivos ("condado 12 recebe a média nacional em todas as versões"; "condado 12 usa a média nacional de temperatura e de neve observada"). A docstring de `clima_por_condado` ainda orienta "use só `hora_repetida` = False" sem o aviso dos lags de 48 h e 168 h que o doc agora traz. | `H03-cobertura-espacial-clima.md:9`: "Condado 12 (sem ponto) recebe a média nacional em todas."; `H04-neve-paineis.md:52`: "Condado 12 (sem estação) usa a média nacional de temperatura e de neve observada." `git diff f48605a HEAD -- src/dados/clima.py` vazio. |
| R4-6 | baixa | A — afirmações sem evidência | `docs/tratamento.md:169-172` | "A verificação confirmou por mutação que o teste de evidência sozinho não pega a remoção da truncagem; os outros pegam." Pela própria verificação da rev.3, as mutações foram pegas pelos 2 testes unitários e pelo teste do `sha256`. `test_neve_acumulada_nao_e_negativa`, listado na linha 170, lê a saída gravada e só pega a mutação se o pipeline for rodado de novo. Isso não foi medido em mutação. | `verificacao.md`, rev.3, item "Mutações": "As mutações reprovam só nos 2 testes unitários e no do sha256". |
| R4-7 | baixa | estilo | `tests/test_dados_tratamento.py:143-145` | `99ae8d3` apagou as duas linhas em branco entre o fim do novo teste e `def test_previsao_hora_repetida_do_outono_e_mantida_e_sinalizada` (PEP 8, E302). Não muda o comportamento. | `git show 99ae8d3 -- tests/test_dados_tratamento.py`: as linhas em branco aparecem como removidas antes de `def test_previsao_hora_repetida…`. |

Nenhum achado crítico ou alto.

### Cobertura do checklist (delta)

- **A — Vazamento temporal:** o delta não toca `disponibilidade.py`, `neve.py`, `clima.py`, `pipeline.py` nem `src/enefit`. As saídas são idênticas byte a byte, então nenhuma regra de corte mudou.
- **A — Vazamento na validação:** não se aplica ao PR-02. A validação é do PR-03 e não foi reverificada.
- **A — Junções:** nenhuma junção muda. O aviso novo sobre os lags (R2-1) confere com os dados (264 por lag).
- **A — Cálculos:** nenhum cálculo muda. O teste unitário novo checa a ordem truncagem → média com valores que distinguem os dois casos.
- **A — Afirmações sem evidência:** R4-1, R4-3, R4-4, R4-5 e R4-6.
- **A — Tratamentos:** a truncagem segue rastreável à decisão 15 em código e doc, com a exceção de `docs/tratamento.md:25` (R4-3).
- **B — Segredos e `.gitignore`:** sem segredo; `data/` e `.env` seguem no `.gitignore`.
- **B — Dependências:** nenhuma nova. O `requirements.txt` do merge contém o da `main`. pip-audit sem vulnerabilidade.
- **B — bandit:** nenhum achado em `src/dados`.
- **B — SQL, API e painel, usuário somente leitura, caminhos de entrada, variáveis de ambiente, Docker, GitHub Actions, `.claude/agents/`:** não se aplicam. O delta do PR-02 não toca nada disso.

### O que não consegui verificar e por quê

- **Aprovação humana das decisões 14 (H15) e 15 (truncagem) no portão:** o diff mostra o texto, não quem aprovou. Cabe ao portão.
- **Código do PR-03:** fora do escopo, por instrução. Conferi só que os arquivos dele são idênticos aos da `main`.
- **Ordem das etapas para o auditor:** o último commit que muda código ou doc é o merge `97cffb0`, de 23:33. Esta verificação cobre esse commit. Nenhum QA rodou depois de `99ae8d3` nem do merge. Se o processo exigir QA depois do último código, ou se R4-1, R4-3 ou R4-5 forem corrigidos, falta essa etapa.
- Tokens e custo desta execução: não medidos.

## Revisão 4b — verificação do delta (97cffb0..HEAD)

HEAD verificado: `4bcd5f2` (igual a `origin/claude/compassionate-dirac-8j0pcq`, árvore limpa). Depois de `git fetch`, `origin/main` (`4daba38`, merge do PR #8 = PR-03) está contido no HEAD: não há commit da `main` por mesclar. Delta: um commit, 5 arquivos (`agentes/registro/PR-02/verificacao.md` +67, `agentes/registro/uso_ia_execucoes.csv` +2, `docs/tratamento.md`, `src/dados/clima.py`, `tests/test_dados_tratamento.py`).

Veredito do delta: **APROVADO COM RESSALVAS**. R4-2 a R4-7 foram aplicados como declarado. O delta só toca doc, docstring, espaçamento e registros. Nenhum achado crítico, alto ou médio novo. Ficam abertos R4-1 (média, de propósito para o QA, que roda em seguida) e um achado baixo novo (R4b-1), que não exige correção antes do merge.

O que foi conferido e bateu:

- **Só doc, docstring e espaçamento no código.** Comparei a AST de `97cffb0` com a do HEAD, sem docstrings: é igual em `src/dados/clima.py` e em `tests/test_dados_tratamento.py`. Em `clima.py` só mudam a docstring do módulo e a de `clima_por_condado`. No teste, a AST é igual até com as docstrings, ou seja, só mudou espaçamento. `git diff 97cffb0..HEAD` não toca `requirements*.txt`, `.gitignore` nem nenhum outro arquivo de `src/` ou `tests/`.
- **`verificacao.md`:** o delta só acrescenta a seção "Revisão 4", sem remover nada (0 linhas removidas).
- **Saídas do pipeline iguais.** Rodei o pipeline do HEAD (`git archive HEAD`, `python -I`, saída no scratchpad `rev4b/saida`). Os 10 Parquet têm sha256 igual aos de `data/processado/` e aos da execução de `97cffb0` (`rev4/saida`). O `contagens.json` saiu byte a byte igual ao de `data/processado/`. Contra o de `97cffb0`, a única diferença é `codigo.sha256`.
- **sha256 do código conferido contra o gravado.** `hash_do_codigo()` sobre o `src/dados` do HEAD limpo e sobre a árvore de trabalho dá `645b9c78dd7f…cb81`, o mesmo valor gravado em `data/processado/contagens.json` (o anterior era `408b7be0…`, mudou por causa de `clima.py`). A saída gravada foi regenerada às 23:43:41–23:44:01, antes do commit `4bcd5f2` (23:44:17), com o código do commit. `test_a_saida_gravada_e_do_codigo_atual` passa.
- **pytest no repositório real:** 458 passam e 3 xfail (os do PR-01, já conhecidos), em 4 min 25 s.
- **bandit 1.9.4** `-r src/dados tests/test_dados_tratamento.py` (B101 ignorado por causa dos `assert` de teste): nenhum achado. **pip-audit 2.10.1** `-r requirements.txt -r requirements-dev.txt`: nenhuma vulnerabilidade conhecida. As dependências não mudam no delta. Nenhum segredo nas linhas acrescentadas: as buscas por password, secret, token, api_key, `postgres://`, `KAGGLE_KEY` e NEON só acham texto de relatório.
- **CSV de uso de IA:** 72 registros, todos com os 10 campos do `processo.md`, e 2 linhas novas no fim (`git diff --numstat`: +2 −0): a do verificador da rev.4 e a do programador (merge + correções).

**Situação de cada correção:**

| Item | Situação | Onde |
|---|---|---|
| R4-1 | **aberto** (de propósito, fica para o QA) | `tests/funcionais/test_pr02_funcional.py:667` ainda tem `assert "## 14." in dec`. Seguem também o comentário da `:506` e o nome do teste da `:652`. `git grep "## 14\."` fora de `agentes/registro`: só `decisoes.md:103` (H15) e essa linha. Não conta como falha de processo nesta rodada. |
| R4-2 | aplicada | `uso_ia_execucoes.csv`, última linha: programador, `claude-sonnet-5-5`, com a nota "merge da main (PR-03) com resolução de conflitos, renumeração da decisão de truncagem para 15 e correção dos achados R4-2 a R4-7". Também entrou a linha do verificador da rev.4. |
| R4-3 | aplicada | `docs/tratamento.md:25`: "decisões 2 (H13) e 15; H27". No HEAD, nenhum "decisão 14" ou "e 14" sobra em `src`, `docs`, `tests` ou `hipoteses` referindo-se à truncagem (fora o R4-1). |
| R4-4 | aplicada | `docs/tratamento.md:70` não aponta mais para um achado inexistente. A conta (292 de horário padrão, mais 2 e 2) bate com as linhas 66-68. Ver R4b-1 sobre a atribuição dos 294. |
| R4-5 | aplicada | `src/dados/clima.py:6-7`: tirou as aspas, avisa "resumos, não citações literais" e cita H03 linhas 9 e 23, que conferem ("Condado 12 (sem ponto) recebe a média nacional em todas."; "média nacional em todas as versões"), além da H04 (linha 52 confere). A citação entre aspas que sobrou, "sem média nacional" da decisão 7, é literal (`decisoes.md:77`). `:60-61`: a docstring de `clima_por_condado` agora traz o aviso dos lags de 48 h e 168 h (264 linhas sem par ou duplicadas), igual a `docs/tratamento.md:49-52`, cujo número eu já tinha conferido nos dados na rev.4. |
| R4-6 | aplicada | `docs/tratamento.md:173-175`: separa o que a mutação mediu (dois unitários pegam, o de evidência sozinho não pega) do que não foi medido (`test_neve_acumulada_nao_e_negativa` só pega depois de reprocessar; o do `sha256` falha antes). Bate com a rev.3 desta verificação. |
| R4-7 | aplicada | `tests/test_dados_tratamento.py:145-146`: as duas linhas em branco antes de `def test_previsao_hora_repetida_do_outono_e_mantida_e_sinalizada` (`:147`) voltaram. |

### Achados

| # | Severidade | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| R4-1 | média (aberto, fica para o QA) | A — afirmações sem evidência (teste) | `tests/funcionais/test_pr02_funcional.py:667`, `:506`, `:652` | Igual à rev.4. Não foi tratado neste delta, como previsto. | `git diff 97cffb0..HEAD -- tests/funcionais` vazio; `:667` `assert "## 14." in dec and "com_neve" in dec`. |
| R4b-1 | baixa | A — afirmações sem evidência (atribuição) | `docs/tratamento.md:70` | "Uma medição anterior deste PR deu 294 dias e a verificação independente, 292". Os 294 vieram da **primeira verificação independente** e não de uma medição do código ou da doc do PR. A doc só os adotou depois, na rev.1. E "a verificação independente", no singular, não diz qual das verificações deu 292. A frase não cita fonte, mas também não aponta para um lugar errado (que era o problema do R4-4), e o número válido está certo. Corrigir é opcional e não justifica um novo ciclo. | `git log -S "294 dias" -- docs agentes/registro/PR-02`: a primeira ocorrência é `fe0bd18` (verificação, achado 4: "também não vale nesses 294 dias"). Em `docs/tratamento.md`, o número só aparece a partir de `97a6490` (rev.1, linhas 62-63). |

Nenhum achado crítico ou alto.

### Cobertura do checklist (delta)

- **A — Vazamento temporal, junções, cálculos:** nenhuma mudança de código executável (AST igual sem docstrings). As saídas são idênticas byte a byte (10 Parquet e as contagens), então nenhuma regra de corte, junção ou cálculo mudou. O aviso novo na docstring sobre os lags confere com o doc e com a contagem de 264 por lag feita na rev.4.
- **A — Vazamento na validação:** não se aplica, porque o delta não toca `src/validacao`.
- **A — Afirmações sem evidência:** as afirmações novas (fontes do condado 12, aviso dos lags, cobertura por mutação, 292 dias) foram conferidas contra os arquivos citados e contra esta verificação. Só resta R4b-1, que é baixo, e R4-1 segue aberto.
- **A — Tratamentos:** a truncagem segue rastreável à decisão 15 também na tabela-resumo (`docs/tratamento.md:25`).
- **B — Segredos e `.gitignore`:** nenhum segredo. `.gitignore` não muda no delta.
- **B — Dependências:** nenhuma nova. pip-audit sem vulnerabilidade.
- **B — bandit:** nenhum achado.
- **B — SQL, API e painel, usuário somente leitura, caminhos de entrada, variáveis de ambiente, Docker, GitHub Actions, `.claude/agents/`:** não se aplicam, porque o delta não toca nada disso.
- **Estilo (sem regra no repositório):** `src/dados/clima.py:6-7` ficaram com 156 e 151 caracteres. Não há configuração de linter no repositório, e outros módulos de `src/dados` já passam de 120. Não registro como achado.

### O que não consegui verificar e por quê

- **Se o merge `97cffb0` e as correções de `4bcd5f2` foram uma única execução.** O CSV traz uma só linha de programador para os dois. Os commits trazem o mesmo `Claude-Session`, o que é compatível com uma execução só, mas o diff não prova isso. Se tiverem sido duas, falta uma linha.
- **Aprovação humana das decisões 14 (H15) e 15 (truncagem) no portão:** o diff não mostra isso. Cabe ao portão.
- **Ordem das etapas para o auditor:** esta verificação cobre o último commit de código ou doc (`4bcd5f2`). O QA ainda precisa rodar depois dela, e é ele que deve fechar o R4-1. Se o QA mudar `tests/funcionais/test_pr02_funcional.py`, isso é teste, não código de `src/dados`: o sha256 e as saídas não mudam. Mesmo assim, o delta do QA fica fora desta verificação.
- **QA rodando em paralelo na mesma árvore:** às 23:50:58 UTC, depois de o meu pytest terminar (23:50:05) e depois do pipeline (23:45), apareceram modificações **não commitadas** em `tests/funcionais/test_pr02_funcional.py` (+3 −3: comentário da `:506` e nome do teste da `:652` passam para 15, e o assert da `:667` vira `"## 15. Truncar" in dec`, que casa com `decisoes.md:111`), em `agentes/registro/PR-02/qa.md` e uma linha de QA no CSV. Pelo texto, isso fecha o R4-1, mas fica fora desta verificação: não está no HEAD e eu não rodei os testes com essa mudança. O pytest e o pipeline desta rodada usaram o conteúdo commitado desse arquivo.
- Tokens e custo desta execução: não medidos.
