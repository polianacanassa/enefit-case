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
