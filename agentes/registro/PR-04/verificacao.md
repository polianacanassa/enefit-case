# Verificação — PR-04

Veredito: APROVADO COM RESSALVAS

Escopo verificado: `git diff origin/main...claude/compassionate-dirac-8j0pcq` (7 commits, 74864ee..30d029e; `origin/main` contida no HEAD).
Entradas: o diff, `agentes/registro/PR-04/tarefa.md`, `hipoteses/decisoes.md` e os resultados de hipótese citados (H01, H24).
Não recebi a descrição do PR.

Execuções desta verificação (nenhuma alteração no repositório além deste arquivo e da linha no CSV; sem commit):
- `pytest`: 497 passed, 3 xfailed (321 s), com `data/processado/` presente, ou seja, os testes de integração do PR-04 rodaram.
- `bandit -r src/modelo src/validacao`: 0 achados. Com `tests/modelo`: só B101 (`assert` em teste), sem relevância.
- `pip-audit -r requirements.txt`: "No known vulnerabilities found" (inclui `lightgbm`).
- Reprodução, com `python -I` a partir de outra pasta e saídas no scratchpad:
  - `modelo.escolher` refeito: JSON **idêntico** a `resultados/modelo_escolha.json`.
  - `validacao.executar --dados data/processado`: `baseline_metricas.json` **idêntico** ao versionado (o teste só confere o lag escolhido, `n` e MAE; conferi o arquivo inteiro, euros incluídos).
  - `treinar("data/processado", ate="2022-09-29")` + `prever("2022-10-01")` (1º dia da J4): 3.264 linhas, todas com par em `resultados/previsoes_modelo.parquet`, diferença máxima de `previsto_kwh` = 0,0; `erro_eur` recalculado com diferença 0,0. Isso confirma a semente fixa e a equivalência entre o caminho em massa da avaliação e `treinar` + `prever` em dados reais.
  - Todos os números das tabelas de `docs/modelo.md` (seções 3, 4 e 5) conferidos contra `modelo_metricas.json`, `modelo_escolha.json` e `modelo_importancia.json`: batem.

## Achados
| # | Severidade (crítica/alta/média/baixa) | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| 1 | alta | A — afirmações sem evidência | docs/modelo.md:8-9, 155-157, 161 | A conclusão da comparação obrigatória da H01 ("não melhora", "sem efeito mensurável", "abaixo do ruído da semente", "a decisão é neutra") é contrariada pelos números do próprio PR no inverno, a única estação em que a correção muda as horas. A "régua" de ruído (0,72 kWh) é a diferença **geral** entre as sementes 42 e 43. No inverno, a troca de semente muda o MAE em 0,005 kWh, e a H01 muda 0,275 kWh (55 vezes mais), com IC 95% por dia de +0,09 a +0,45, que exclui zero. Pelo JSON, a leitura sustentada é: no inverno, o modelo **com** a correção fica pior por uma margem pequena e mensurável; no total, a diferença é inconclusiva. Como esse resultado vai ao portão para a decisão 1, a conclusão escrita precisa refletir o inverno. | `modelo_metricas.json` → `variantes.*.por_estacao.inverno.mae_kwh`: com correção 33,372; sem correção 33,097; semente 43: 33,367. `h01_so_inverno`: diferença +0,2766, ic95 [0,0932; 0,4549], 90 dias. `ruido_da_semente` (geral): 0,7198. Por estação, a diferença entre as sementes é de 1,40 na primavera, 0,23 no verão, 0,80 no outono e 0,005 no inverno: o ruído está fora do inverno. |
| 2 | média | A — cálculos e contrato de saída | src/modelo/modelo.py:113-118, 142-146; docs/modelo.md:37-38, 179 | `prever(D)` não devolve o formato de `previsoes_baseline.parquet`, que a tarefa exige (item 4). O formato não aceita nulo em `real_kwh` nem em `erro_kwh` (`validacao/formato.py:54-55`) e exclui linhas sem par ("Linhas sem previsão ficam de fora", `resultados/FORMATO.md`). Há dois casos. (a) Em produção, sem alvo de D, todas as linhas saem com `real_kwh` e `erro_kwh` nulos. (b) Na avaliação, a grade usa a união de **todos** os segmentos que já apareceram em fotos do cliente até D-2 (`drop_duplicates` sobre todo o histórico), e não a foto de D-2 como dizem a docstring (linha 113) e `docs/modelo.md:179`. Com isso, entram segmentos sem alvo em D. O teste `test_a_grade_do_dia_cobre_todas_as_linhas_do_alvo` só confere um sentido (alvo ⊂ grade), e os testes sintéticos usam grade igual ao alvo, por isso não pegam o problema. `docs/modelo.md:37-38` documenta os nulos, o que contradiz `FORMATO.md`. | Script em bases sintéticas, sem alvo para 2022-04-10: 96/96 linhas com `real_kwh` nulo; `validar_formato` → "previsto, real e erro em kWh não aceitam nulo". Dados reais, `prever("2022-04-01")` com o modelo até 2022-03-30: 48 linhas nulas (condado 7, is_business 0, product_type 2) e `validar_formato` falha. Nas janelas (2022-04-01 a 2023-05-31), a grade tem 32.826 linhas sem alvo em 338 dos 426 dias. `resultados/previsoes_modelo.parquet` não é afetado, porque a avaliação em massa usa as linhas do alvo como grade. |
| 3 | média | A — tratamentos rastreáveis a decisão | docs/modelo.md:174-176 | A decisão 15 (decisoes.md:125-131) manda o PR-04 "rodar o modelo de inverno com e sem a truncagem" do `snowfall` e da `total_precipitation` previstos. Não foi feito. O documento registra a pendência e a justifica por inferência (neve = 0,1% do ganho), mas a truncagem também afeta `prev_total_precipitation` e `prev_snowfall`, atributos do modelo que não passam pela neve acumulada. A obrigação da decisão fica aberta e precisa de decisão no portão (cumprir ou dispensar). | decisoes.md:125 ("o PR-04 confirma rodando o modelo com e sem a truncagem") e :131 ("O PR-04 deve rodar o modelo de inverno com e sem ela"). `atributos.py:44-47` inclui `snowfall` e `total_precipitation` previstos como atributos diretos. |
| 4 | baixa | A — afirmações sem evidência | docs/modelo.md:4; src/modelo/modelo.py:1 | O PR atribui à decisão 11 a regra "modelos separados ficam para a H22". A decisão 11 diz o contrário: "A escolha entre modelo único e modelos separados será decidida no **PR-04, com capacidade igual**". Quem tirou H22 do escopo foi a tarefa, não a decisão. Assim, a decisão 11 continua sem resolução, e `docs/modelo.md:177` não registra isso como pendência. | hipoteses/decisoes.md:91-93; tarefa.md:29 ("Fora do escopo: Modelos separados (H22)"). |
| 5 | baixa | A — afirmações sem evidência | docs/modelo.md:164-168 | A decisão 12 pede validar a base 10 contra 15 °C "fora da amostra". A sensibilidade da H24 foi feita em fev–mai/2023 (H24, linhas 15-20), período que está dentro de J6–J7 da comparação do PR-04, e o documento não aponta a sobreposição. Além disso, "no sentido da decisão 12" vale só no total: nas estações frias, onde graus-dia importam, a base 10 tem MAE menor (inverno 33,313 contra 33,372; outono 38,258 contra 38,296). A vantagem da base 15 vem da primavera e do verão, onde o ruído da semente é maior (1,40 e 0,23). A conclusão "inconclusivo" se mantém, mas a frase aponta um sentido que os dados por estação não mostram. | `hipoteses/resultados/H24-consumo-temperatura-nao-linear.md:15-20`; `modelo_metricas.json` → `variantes.graus_dia_base_10.por_estacao`. |
| 6 | baixa | A — junções e tratamentos | src/modelo/atributos.py:136-138, 156-157 | O comentário diz "só a primeira ocorrência da hora local", mas `~p["hora_repetida"]` descarta **as duas** ocorrências: `hora_repetida` é True nas duas (`dados/tratamento.py:35`, `dados/clima.py:78`). Efeito: as agregações diárias previstas (`prev_temp_media_dia`, `prev_temp_min_dia`, `prev_rad_total_dia`) dos dias de troca de outono usam 23 h, e `hist_*_lag48h` fica nulo às 03h dois dias depois. O alvo das 03h desses dias já foi descartado (H02), então não há linha de alvo sem previsão. O efeito é pequeno, mas o comentário descreve outro tratamento. | `dados/tratamento.py:34-35`: `transform("size") > 1` marca as duas linhas. `dados/clima.py:78` faz o mesmo na tabela por condado. |
| 7 | baixa | A — afirmações sem evidência | docs/modelo.md:56-59 | O documento afirma que o teste com dados reais troca por lixo "alvo de D-1 em diante, histórico depois do corte, rodadas de previsão de D em diante, fotos do cliente, neve". O teste real só envenena o alvo. Nas outras bases ele compara as bases completas com o recorte de `disponivel_para`. O envenenamento de todas as bases existe só no teste sintético (`test_atributos.py:82-97`). A comparação com o recorte também prova a propriedade; o problema é a descrição do teste. | tests/modelo/test_modelo_integracao.py:212-214 (só `envenenado["alvo"]`). |
| 8 | baixa | A — afirmações sem evidência (rastreabilidade) | src/modelo/modelo.py:3-10; docs/modelo.md:27-35 | A interface implementada é `treinar(dados_dir, ate)`, com `ate` obrigatório e citação do "contrato do PR-06". A tarefa registrada pede `treinar()` (tarefa.md:17), e nada em `agentes/registro/PR-04/` registra a mudança de contrato. A mudança é coerente com o relógio dos dados e tem teste (`test_treinar_exige_o_corte_ate`, `test_o_treino_nunca_usa_alvo_posterior_ao_corte`), mas só se explica com informação externa ao PR. | tarefa.md:17 contra modelo.py:3-5. |
| 9 | baixa | A — cálculos (reprodutibilidade) | requirements.txt:12 | `lightgbm>=4.3,<5`, mas a reprodutibilidade bit a bit é afirmada só para a 4.7.0 (docs/modelo.md:80). Outra versão menor pode mudar as árvores e os números de `modelo_metricas.json`. O critério de aceite "números reproduzíveis com semente fixa" depende da versão exata. | docs/modelo.md:80 ("LightGBM 4.7.0"); requirements.txt:11-12. |
| 10 | baixa | A — afirmações sem evidência | tests/modelo/test_modelo_integracao.py:243-255 | Os testes dos critérios de aceite "supera a linha de base" e "erro em euros documentado" leem o JSON versionado e não recalculam nada. Uma regressão no código passaria enquanto o JSON não fosse regerado. Mitigação: reproduzi bit a bit um dia real (2022-10-01) e o `modelo_escolha.json`, então o artefato atual é coerente com o código. | Os dois testes só fazem `json.loads(METRICAS...)`. |
| 11 | baixa | B — entradas da API (preparação para o PR-06) | src/modelo/modelo.py:53, 63, 87-88, 128-131 | `prever(D)` sem argumentos usa o estado global `_ULTIMO`, e o `Modelo` guarda as bases completas, com alvo posterior a `ate` e preços. O relógio é respeitado porque `prever` recorta com `disponivel_para` (testado). Numa API com várias requisições, porém, o estado global é compartilhado entre chamadas, e `prever` não valida o tipo nem o intervalo de `dia` (data fora do período dos dados produz grade vazia ou atributos nulos sem erro claro). Não há API neste PR. Fica registrado para o PR-06. | modelo.py:121-141: nenhuma validação de `dia` além do `ValueError` de corte. |

## Cobertura do checklist

### Checklist A — Integridade dos dados e dos cálculos
- **Vazamento temporal: OK.** Conferi cada junção contra a tabela do `CLAUDE.md`:
  - Lags do alvo ≥ 48 h, com recusa explícita de lag menor (`atributos.py:110-111`). `media_7d_mesma_hora` usa os lags de 48 h a 192 h, `media_dia_d2` usa o dia D-2 e `lag_48h_outro_tipo` usa 48 h.
  - Cliente: `merge_asof` com `date ≤ D-2` (`atributos.py:126-130`).
  - Previsão: só a rodada de D-1 (`previsao_da_vespera`, `atributos.py:138`).
  - Histórico deslocado 48 h e média do dia D-2 (`atributos.py:159, 164`). Isso fica dentro do corte "rótulo ≤ D-1 10h" nas duas variantes da H01.
  - Neve: vem do PR-02, com corte em `ultima_hora_historico`.
  - Calendário: conhecido com antecedência.
  - Preço: fora dos atributos (`test_nenhum_atributo_e_preco_nem_gas`, `test_o_preco_nao_altera_a_previsao`). O gás não é lido.
  - Testes de envenenamento: sintéticos (3 dias, incluindo troca de horário) e reais (5 dias, incluindo as duas trocas), com controle de lag de 24 h que falha. Nada de vazamento encontrado.
- **Vazamento na validação: OK.**
  - Janelas temporais crescentes. Em cada janela, o treino usa alvo ≤ D-2 do primeiro dia (`avaliar.py:199`), e os lags dos dias seguintes usam alvo ≤ D-2 de cada dia (equivalente a `treinar` + `prever`, reproduzido em dado real).
  - Perda e número de árvores escolhidos em fev–mar/2022, antes da J1 (`escolher.py:343-344`), com JSON reproduzido idêntico.
  - Nenhuma normalização ou encoding ajustado nos dados (o LightGBM usa categóricas nativas).
  - Não dá para verificar pelo diff se o desenho dos atributos olhou as janelas de avaliação (ver abaixo).
- **Junções: OK, com o achado 6.**
  - `clima.juntar` valida m:1 e o número de linhas em todas as junções de clima, calendário, neve e cliente.
  - Chaves corretas: `county` + `datetime`, `county` + `dia`, SEGMENTO + `dia`.
  - Preço: junção por `datetime` local com checagem de duplicata (`metricas.py:15`).
  - Troca de horário: grade de 24 posições por dia (`atributos.py:51-53`) e hora repetida da previsão e do histórico removida.
  - Não há duplicação de linhas: a avaliação tem as 1.367.540 linhas do alvo nas janelas, que bate com `n`.
- **Cálculos: OK, com o achado 2.**
  - `erro_eur = |erro_kwh| × €/MWh ÷ 1000` em `metricas.py:19` e `avaliar.py:236`; recalculado sem diferença no parquet.
  - MAE correto.
  - A linha de base é comparada nas mesmas 1.362.340 linhas.
  - Os 2.990 sem preço ficam fora da soma em euros e estão documentados.
  - Os números do documento batem com os JSON.
- **Afirmações sem evidência:** achados 1, 4, 5, 7, 8 e 10, mais a frase de `docs/modelo.md:179` no achado 2. O resumo "supera a linha de base em todas as janelas, nas duas séries e nas quatro estações" foi conferido: as 7 janelas, as 2 séries e as 8 células estação × série batem.
- **Tratamentos:**
  - Exclusão de 2021-09-01 do treino: justificada (sem rodada de D-1).
  - `clip(0)` da previsão (`modelo.py:141`): restrição física, o alvo é não negativo.
  - Hora repetida do outono: achado 6.
  - Pendência da decisão 15: achado 3.

### Checklist B — Segurança do código
- Segredos: nenhum token, senha ou string de conexão no diff (grep por password, token, secret, postgres, neon e KAGGLE).
- `.gitignore`: não foi tocado e continua com `data/`, `.env`, `*.parquet` e `*.csv` (exceto o registro).
- SQL: não aplicável (sem banco neste PR).
- Entradas da API e do painel: não há API nem painel. A ressalva para o PR-06 está no achado 11.
- Dependência nova: `lightgbm` (Microsoft, PyPI), justificada pela tarefa e sem vulnerabilidade no `pip-audit`. Fixação da versão: achado 9.
- Execução de comandos: nenhum `subprocess`, `os.system`, `eval`, `exec` ou `pickle` no diff.
- Usuário somente leitura no banco: não aplicável.
- Caminhos de arquivo: só vêm de argumentos de CLI (`argparse`) e de parâmetros de função. Não há entrada externa.
- Variável de ambiente: não aplicável, o PR não lê nenhuma. Sem `data/processado`, `leitura._ler` para com uma mensagem clara (`FileNotFoundError` com a instrução do pipeline).
- Docker e GitHub Actions: não aplicável, nenhum arquivo do tipo no diff.
- `.claude/agents/`: não foi tocado.
- `bandit` e `pip-audit`: sem achados relevantes.

## Itens do checklist não aplicáveis
- B: SQL parametrizado, usuário somente leitura no banco, Docker e workflows, `.claude/agents/`, variáveis de ambiente e credenciais. O PR não tem banco, API, painel, contêiner, workflow nem agentes.

## O que não consegui verificar e por quê
- **Execução completa de `modelo.avaliar`** (4 variantes × 7 janelas, cerca de 14 min pelo documento): não rodei. No lugar, reproduzi bit a bit um dia real da J4 contra `previsoes_modelo.parquet`, o `modelo_escolha.json` e o `baseline_metricas.json`. As variantes da H01, da semente 43 e da base 10 não foram regeradas, então os números delas foram conferidos só por coerência interna do JSON.
- **`modelo_importancia.json`:** não regerado; conferi só a soma por grupo contra o texto.
- **Se a escolha dos atributos (lista de lags, agregados) olhou as janelas de avaliação:** é uma questão de processo, invisível no diff.
- **Reprodutibilidade em outra máquina ou com outra versão do LightGBM:** testei só neste ambiente (LightGBM 4.7.0, 4 threads).
- **Correção do atributo de neve para o próprio dia D:** vem do PR-02 e não foi reverificada aqui; o envenenamento só cobre `dia > D`.
