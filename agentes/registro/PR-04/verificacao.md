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

## Revisão 1 — verificação do delta (312afbe..HEAD)

Veredito: APROVADO COM RESSALVAS

Escopo: `git diff 312afbe..HEAD` (3 commits: b441db6, 2684b84, ec3a389; 10 arquivos, +220 −49), na branch `claude/compassionate-dirac-8j0pcq`, depois de `git fetch origin` (a branch local está igual à remota).
Entradas: o diff, `agentes/registro/PR-04/tarefa.md`, `hipoteses/decisoes.md`, `resultados/modelo_metricas.json` e a seção "Achados" acima. Não recebi a descrição do PR.

Execuções (nenhuma alteração no repositório além desta seção e da linha no CSV; sem commit; a avaliação completa de 14 min **não** foi rodada):
- `pytest tests/modelo tests/validacao tests/funcionais`: 302 passed, 3 xfailed (294 s), nenhum skip. Os testes com `data/processado` rodaram, incluindo os dois testes novos de integração. São todos os testes que importam `validacao.formato` ou `modelo` (conferido com grep); o resto da suíte não é afetado pelo delta.
- `bandit` 1.9.4 em `src/modelo/modelo.py` e `src/validacao/formato.py`: 0 achados. Nos testes alterados: só B101 (`assert`), sem relevância.
- `pip-audit -r requirements.txt` (com `lightgbm==4.7.0`): "No known vulnerabilities found". A versão instalada é 4.7.0.
- `validar_formato` sobre os dois arquivos de avaliação atuais: `previsoes_baseline.parquet` (1.362.340 linhas) e `previsoes_modelo.parquet` (1.367.540) passam, com 0 nulos em `real_kwh` e `erro_kwh`.
- Scripts de checagem com `python -I`, gravados no scratchpad: cobertura entre a foto de D-2 e o alvo nos dados reais; arquivo de avaliação com nulos passando no validador (achado R1-2).

### Situação dos achados 1 a 11

| # | Como foi tratado | Conferido em | Situação |
|---|---|---|---|
| 1 | A conclusão da H01 foi reescrita pelo inverno, e a decisão 16 foi registrada (mantida por prazo). A revisão foi para as pendências. | docs/modelo.md:8-10, 150-175; hipoteses/decisoes.md:135-145; agentes/evolucao-processo.md:35 | Corrigido. Os números batem com o JSON (ver (c) abaixo). Há uma afirmação nova errada, que eu mesmo introduzi no achado 1 original: achado R1-1. |
| 2 | Grade feita com a foto de exatamente D-2. `validar_formato` passa a aceitar `real_kwh` e `erro_kwh` nulos, só juntos. Há testes para os dois casos (sintéticos e com dados reais). | src/modelo/modelo.py:112-126; src/validacao/formato.py:54-65; tests/modelo/test_modelo.py:177-238; tests/modelo/test_modelo_integracao.py:45-71 | Corrigido. O delta, porém, enfraquece a validação dos arquivos de avaliação e traz descrições imprecisas: achados R1-2 a R1-5. |
| 3 | Decisão 15 dispensada por prazo (decisão 17) e registrada como pendência. | hipoteses/decisoes.md:147-149; docs/modelo.md:185-189; agentes/evolucao-processo.md:36 | Registrado como pendência. |
| 4 | Decisão 11 registrada como aberta (decisão 17) e como pendência. | hipoteses/decisoes.md:151; docs/modelo.md:190-191; agentes/evolucao-processo.md:37 | Pendência registrada, mas a atribuição errada continua em três lugares: achado R1-6. |
| 5 | Registrado como pendência, com a sobreposição à H24 e os números por estação. | docs/modelo.md:196-199; agentes/evolucao-processo.md:38 | Registrado como pendência. A frase "no sentido da decisão 12" continua em docs/modelo.md:180, mas a pendência a qualifica. |
| 6 | Registrado como pendência. O código não mudou. | docs/modelo.md:200-202 | Registrado como pendência. |
| 7 | Registrado como pendência. | docs/modelo.md:203-205 | Registrado como pendência. |
| 8 | Mudança de contrato registrada em `tarefa.md`, com o teste do corte. | agentes/registro/PR-04/tarefa.md:17, 34-37 | Corrigido. |
| 9 | `lightgbm==4.7.0`. | requirements.txt:8-9 | Corrigido. pip-audit limpo e versão instalada igual. |
| 10 | Registrado como pendência. | docs/modelo.md:206-207 | Registrado como pendência. |
| 11 | Registrado como pendência para o PR-06. | docs/modelo.md:208-209 | Registrado como pendência. |

### Pontos pedidos

- **(a) Nova regra de `validar_formato`.** A regra está implementada como declarada:
  - `previsto_kwh` continua sem aceitar nulo.
  - `real_kwh` e `erro_kwh` só podem ser nulos juntos.
  - A identidade `erro = previsto − real` é conferida nas linhas com alvo.
  - `erro_eur` precisa ser nulo quando falta preço ou alvo.

  Os testes do PR-03 (`tests/validacao`, `tests/funcionais`) não foram alterados e passam. Nenhum deles testava um `real_kwh` nulo, então nenhum perdeu força. A regra, porém, é incondicional: vale também em `gravar()`, que grava os arquivos de avaliação. Isso **enfraquece** a validação desses arquivos (achado R1-2).
- **(b) `grade_do_dia`.** A grade usa `c["date"] == D-2` sobre as bases já recortadas por `disponivel_para` (`date ≤ D-2`), então o relógio dos dados segue respeitado. `date` é `datetime64` normalizado. Sem a foto de D-2, a função para com `ValueError` e mensagem clara (há teste). Nos dados reais, nenhum dia de 2021-09-03 a 2023-05-31 fica sem foto de D-2. Os atributos de cliente continuam com `merge_asof ≤ D-2`, o que é coerente.
- **(c) Números da H01.** Todos batem com `modelo_metricas.json`:
  - Inverno: com correção 33,3717; sem correção 33,0965; diferença 0,2751.
  - `h01_so_inverno`: 0,2766, IC [0,0932; 0,4549], 90 dias.
  - Semente 43 no inverno: 33,3669, diferença 0,0048 ≈ 0,005.
  - Total: +0,1057, IC [−0,0345; 0,2478].
  - Euros: (10.933.486 − 10.930.706) / 10.930.706 = 0,025% ≈ 0,03%.

  O texto apresenta o "0,275" (diferença dos MAE agregados) ao lado do IC da média diária (centro em 0,277). Isso é coerente o bastante. "Cerca de 55 vezes" é a razão dos valores arredondados; a razão exata é 57. Nenhuma das duas coisas é achado. O problema está na afirmação qualitativa sobre a estação (R1-1).
- **(d) Versão do LightGBM.** `lightgbm==4.7.0`, conferido acima.

### Achados do delta
| # | Severidade (crítica/alta/média/baixa) | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| R1-1 | média | A — afirmações sem evidência | docs/modelo.md:9, 157-158; hipoteses/decisoes.md:139 | "O inverno é a única estação em que a correção desloca as horas" é falso. A correção desloca o rótulo em todo o horário padrão (UTC+2), de 30/10/2022 a 25/03/2023: 32 dias do outono e 25 da primavera, além dos 90 do inverno. 57 dos 147 dias deslocados (39%) ficam fora do inverno. **O erro vem do meu achado 1 original**, que usou a mesma frase. A direção da conclusão do inverno se mantém, e no outono (+0,018) e na primavera (+0,037) a correção também fica levemente pior. Mesmo assim, a fatia que tem informação é o período de horário padrão, não a estação meteorológica. A frase está na decisão 16, que é registro do portão, e orienta a revisão pendente (evolucao-processo.md:35 manda "comparar por estação"). | `src/dados/tratamento.py:92`: "No horário padrão (UTC+2) a hora local é o rótulo menos 1 h; no verão (UTC+3) é igual ao rótulo." `src/modelo/avaliar.py:33-37`: inverno = dez–fev. `Europe/Tallinn`: UTC+2 em jan–mar e nov–dez. `modelo_metricas.json`, `por_estacao`, com contra sem correção: outono 38,296 contra 38,278; primavera 63,606 contra 63,568. |
| R1-2 | média | A — vazamento na validação / cálculos (salvaguarda) | src/validacao/formato.py:54-65; src/validacao/formato.py:73-75 (`gravar`); src/validacao/executar.py:85; src/modelo/avaliar.py:149 | A tolerância a nulos em `real_kwh` e `erro_kwh` não depende do contexto. `gravar()`, que grava `previsoes_baseline.parquet` e `previsoes_modelo.parquet`, passa a aceitar linhas de avaliação sem alvo. Era exatamente o defeito que a regra antiga pegava, por exemplo numa junção que perde o alvo. Nesse caso, as métricas não acusam nada: `.mean()` ignora o nulo no MAE, e `n_sem_preco` (avaliar.py:69; validacao/metricas.py:36) conta essas linhas como "sem preço". `resultados/FORMATO.md:56` afirma que os arquivos de avaliação não têm nulo nesses campos, mas nada no código garante isso. `docs/modelo.md:40` diz que o validador aceita nulos "só nessa situação" (dia sem alvo), mas o validador não tem como saber disso. Hoje não há dano, porque os dois arquivos atuais têm 0 nulos e a avaliação em massa usa as linhas do alvo como grade. A salvaguarda, porém, se perdeu. | Script com `python -I` (scratchpad/formato_check.py): 1.000 linhas de `previsoes_modelo.parquet`, 300 delas com `real_kwh`, `erro_kwh` e `erro_eur` nulos. `validar_formato` e `gravar` aceitam o arquivo; o MAE muda de 28,574 para 29,757 sem erro, e `n_sem_preco` passa a contar 300. Não há teste de que um arquivo de avaliação com alvo nulo seja recusado. |
| R1-3 | baixa | A — afirmações sem evidência | resultados/FORMATO.md:21; docs/modelo.md:39-40; src/modelo/modelo.py:133-134 | "Nulo só em previsão de dia sem alvo" descreve um caso por dia, mas os nulos acontecem por linha. Num dia **com** alvo, um segmento da foto de D-2 que não tem alvo em D sai com `real_kwh` e `erro_kwh` nulos, misturado às linhas preenchidas. Isso é coerente com a grade da foto, mas o contrato escrito não descreve esse caso. | Dados reais, janelas de 2022-04-01 a 2023-05-31: 40 segmentos-dia da foto de D-2 sem alvo em D, em 36 dias (por exemplo, condado 7, is_business 0, product_type 2 em 2022-05-01 e 2022-05-02). |
| R1-4 | baixa | A — afirmações sem evidência (teste) | tests/modelo/test_modelo_integracao.py:71 | `assert len(sem) >= len(com)` é uma tautologia. A grade não depende do alvo, então os dois comprimentos são sempre iguais. O comentário ("a grade da foto prevê também segmentos sem alvo no dia") afirma algo que o teste não verifica. Ele não confere que `com` tem linhas nulas quando há segmento da foto sem alvo. | `modelo.py:146-151`: a grade vem de `disp` (sem uso do alvo de D), e o alvo entra só num `merge how="left"`. |
| R1-5 | baixa | A — afirmações sem evidência | docs/modelo.md:219-220 | Os "180 segmentos-dia em 49 dias" incluem 122 segmentos-dia de 2021-09-01 e 2021-09-02. Nesses dias não há nenhuma foto de D-2, e `prever` para com `ValueError`: não é um caso de "segmento que fica sem previsão". Os segmentos novos de fato são 58 segmentos-dia em 47 dias no período todo e 36 em 35 dias (1.728 linhas do alvo) nas janelas de avaliação. | Script `python -I` (scratchpad/grade_check2.py): 58 + 122 = 180 e 47 + 2 = 49. |
| R1-6 | baixa | A — afirmações sem evidência | docs/modelo.md:4; src/modelo/modelo.py:1; requirements.txt:8 | O achado 4 foi tratado como pendência, mas a atribuição errada continua: "decisão 11: modelos separados ficam para a H22" e "LightGBM único [...] decisão 11". Agora o documento se contradiz, porque a seção 6 (docs/modelo.md:190-191) e a decisão 17 dizem que a decisão 11 continua aberta. | grep "decisão 11" nos três arquivos. |

### Cobertura do checklist (delta)

**Checklist A — Integridade dos dados e dos cálculos**
- **Vazamento temporal: OK.**
  - A grade usa só a foto de D-2, dentro do recorte de `disponivel_para`.
  - O alvo de D entra só na coluna de comparação. `test_prever_com_e_sem_alvo_dao_a_mesma_previsao` prova que `previsto_kwh` não muda.
  - Nenhum atributo novo.
- **Vazamento na validação:** sem mudança de janelas nem de ajuste. A salvaguarda do formato foi enfraquecida (R1-2).
- **Junções:** a grade é um produto cruzado de segmentos únicos (`drop_duplicates`), consumo e produção e as horas de D (sem as 03h nos dias de troca). Não há risco de duplicação, e o validador continua recusando chave duplicada.
- **Cálculos:** `erro_eur` segue igual a |erro| × preço ÷ 1000 nas linhas com alvo e preço, e é nulo nas outras. Os números da H01 foram conferidos (ver (c)).
- **Afirmações sem evidência:** R1-1, R1-3, R1-4, R1-5 e R1-6.
- **Tratamentos:** as dispensas das decisões 15 e 11 e a manutenção da decisão 1 estão registradas como decisão do portão em `decisoes.md` (decisões 16 e 17) e em `evolucao-processo.md`.

**Checklist B — Segurança do código**
- Segredos: nenhum no delta. O grep por password, token, secret, postgres, neon e KAGGLE_KEY só encontrou a palavra "tokens" num texto.
- `.gitignore`: não foi tocado.
- Dependências: nenhuma nova. `lightgbm` passou a ter versão exata, e o pip-audit está limpo.
- Execução de comandos: nenhum `subprocess`, `eval` ou `exec`.
- Caminhos de arquivo: nenhum caminho novo vindo de entrada.
- bandit: 0 achados em `src`.
- Entrada de `prever`: `D` continua sem validação de tipo e intervalo (achado 11, pendência para o PR-06). O delta acrescenta a mensagem clara para dia sem foto de D-2.

### Itens do checklist não aplicáveis (delta)
- B: SQL, usuário somente leitura, API e painel, variáveis de ambiente e credenciais, Docker e Actions, `.claude/agents/`. O delta não toca em nada disso.

### O que não consegui verificar e por quê
- **Avaliação completa:** não rodei, por instrução. Os JSON de resultados não mudaram no delta e os arquivos de avaliação atuais continuam válidos; nada no delta altera o caminho em massa (`avaliar.py` não foi tocado).
- **Se as dispensas e a manutenção "por prazo" foram de fato decididas no portão humano:** os arquivos as declaram como decisão do portão, mas a origem da decisão não aparece no diff.
- **A suíte completa:** rodei só os testes que dependem dos módulos alterados (302 + 3 xfail). Os outros testes não importam `validacao.formato` nem `modelo`.
