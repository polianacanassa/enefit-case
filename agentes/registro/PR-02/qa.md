# QA — PR-02

Veredito: APROVADO

Branch `claude/compassionate-dirac-8j0pcq` (HEAD b789180, revisão 2). Arquivo de testes: `tests/funcionais/test_pr02_funcional.py`
(38 testes, 37 passam, 1 falha de propósito = achado de código). Saída tratada gerada pelo QA numa pasta temporária
(`dados.pipeline`, 22 s). Suíte funcional: ~50 s, pico de memória ~3,8 GB (o pipeline em subprocesso; os testes leem
os CSV com `usecols`). Sem `data/extraido/` os testes de dados pulam com mensagem. As referências foram recalculadas
direto dos CSV brutos com pandas/zoneinfo, sem importar as funções de tratamento.

## Critérios de aceite

| Critério | Teste | Resultado |
|---|---|---|
| 528 alvos nulos descartados (126/134/136/132, todos 03:00); soma e `row_id` do restante preservados | `test_c1_528_alvos_nulos_descartados_e_so_eles` | passou |
| ~448 linhas nas trocas: 448 linhas de hora repetida no histórico (2×112×2) e 224 posições vazias (primavera) | `test_c1_cerca_de_448_linhas_nas_trocas_de_horario` | passou |
| Conversão de fuso: 790.274 linhas deslocadas (−1 h só no horário padrão); 786 a 4 descartadas na saída | `test_c1_conversao_de_fuso_desloca_so_o_horario_padrao` | passou |
| `contagens.json` bate com as saídas | `test_c1_contagens_json_bate_com_a_saida` | passou |
| Função das 11h de D-1 não usa nada posterior (limites por base em 7 dias: inverno, verão, trocas, bordas) | `test_c2_funcao_nao_devolve_nada_depois_das_11h_de_d1` | passou |
| Idem, por invariância: valores 1e9 após o corte não mudam a saída (4 dias) | `test_c2_invariancia_a_mudancas_apos_o_corte` | passou |
| Histórico confere com o `data_block_id` do CSV (verdade independente) | `test_c2_historico_confere_com_data_block_id_do_arquivo` | passou |
| Função não altera as entradas | `test_c2_nao_modifica_as_entradas` | passou |
| Nenhuma junção duplica linhas (contagens iguais às do bruto, chaves únicas, soma de `temperature` preservada) | `test_c3_nenhuma_juncao_duplica_linhas` | passou |
| Nada de `data/` no Git (arquivos, histórico, `check-ignore`, nenhum dado grande rastreado) | `test_c4_nenhum_arquivo_de_data_no_git` | passou |
| Escopo: preços +1 h, valores intactos, pico 4.000 e negativos preservados (H02) | `test_precos_somam_1h_...` | passou |
| Radiação prevista truncada em zero, positivos e nulos intactos (61.559 e 41.682 negativos) (H13) | `test_radiacao_prevista_truncada_...` | passou |
| Chaves repetidas da previsão: 896 linhas / 448 chaves mantidas e distintas | `test_previsao_chaves_repetidas_do_outono_...` | passou |
| Mapeamento estação → condado com coordenadas arredondadas (49 casam), condado 12 com média nacional de 112 estações (conferida contra o bruto) | `test_mapeamento_estacao_condado_e_condado_12`, `test_condados_com_estacao_nao_incluem_estacoes_de_outros` | passou |
| Calendário EE (21 feriados, vésperas, fim de semana, 637 dias contíguos) | `test_calendario_feriados_estonia` | passou |
| Neve: 16×637 linhas, sem neve em jun–ago, `com_neve` = acumulada ≥ 1 cm | `test_neve_cobertura_e_sazonalidade` | passou |
| Neve acumulada não negativa | `test_neve_acumulada_nao_e_negativa` | **FALHOU: achado de código** |
| `requirements.txt` com pandas, pyarrow, numpy e holidays fixada | `test_requirements_lista_as_dependencias_usadas` | passou |

## Casos extremos

| Caso | Comportamento esperado | Obtido | Passou? |
|---|---|---|---|
| Dia de troca, previsão (primavera 27/03/2022) | 23 linhas por estação, sem 03:00 | 23, sem 03:00 | sim |
| Dia de troca, previsão (outono 30/10/2022) | 25 por estação, 224 linhas `hora_repetida` | confere | sim |
| Dia de troca, alvo | sem nulo e sem hora 03 nos 4 dias | confere | sim |
| Hora nula/duplicada no histórico e preços | 448 repetidas mantidas, 2 horas ausentes (03:00 local de 27/03/2022 e 26/03/2023), 2 `hora_troca` (02:00 CET de 31/10/2021 e 30/10/2022) | confere | sim |
| Previsão ausente para um condado | a função não inventa valor nem quebra (sintético); nos dados reais todos os 16 condados têm 24 h em dias normais | confere | sim |
| Condado 12 sem estação | média nacional (112 estações), `media_nacional` = True; só ele | confere | sim |
| Primeiros dias sem cliente/alvo (D = 01/09/2021 a 03/09/2021) | tabelas vazias em D=01/09; só a foto de 01/09 em D=03/09 | confere | sim |
| Segmento que aparece sem histórico (16 segmentos nascem depois de 04/09/2021) e segmento que some (8) | nada antes do início; histórico do que sumiu permanece | confere | sim |
| Picos de preço e preços negativos | 4.000 €/MWh e negativos intactos, pico de 17h CET vira 18h local | confere | sim |
| Dia como texto, Timestamp com hora, dicionário vazio | mesma saída; hora do dia ignorada | confere | sim |
| Neve prevista negativa (ruído do modelo) | neve acumulada >= 0 | 180 de 10.192 condado-dias entre −0,0019 e 0 cm | **não** |

## Falhas do rascunho: análise teste × código

O rascunho tinha 4 falhas. Três eram erro do teste, uma é erro do código.

1. `test_precos_duas_horas_ausentes_...`: **erro do teste.** Ele comparava a coluna original `forecast_date` (CET) com 03:00,
   mas a especificação (docs, H02) diz que a hora que falta é 02:00 CET, que vira 03:00 local. O código está certo. Teste
   reescrito para checar as duas colunas e as datas exatas das 2 linhas `hora_troca`.
2. `test_mapeamento_estacao_condado_e_condado_12`: **erro do teste.** `DataFrame.query("origin_datetime == '2022-07-01 02:00:00'")`
   contra `datetime64[us]` devolve vazio neste pandas, na referência e na saída (a linha existe: 23,9166 °C nas duas). Trocado
   por máscara booleana; o valor do condado 12 bate com a média das 112 estações do bruto.
3. `test_c4_nenhum_arquivo_de_data_no_git`: **erro do teste.** O filtro "csv só em tests/ ou docs/" reprovava
   `agentes/registro/uso_ia*.csv`, que são registros e não dados. Trocado por: nenhum arquivo rastreado em `data/` e nenhum
   arquivo grande rastreado.
4. `test_neve_cobertura_e_sazonalidade` (exigia neve >= 0): **erro do código** (baixo). A previsão traz `snowfall` ligeiramente
   negativo (36.466 linhas, mínimo −3,8e-6 m, ruído numérico), o PR só trunca a radiação (H13) e a soma passa para a neve acumulada:
   180 condado-dias com valor negativo, mínimo −0,0019 cm. Não muda `com_neve` (limiar 1 cm), então o impacto é nulo no atributo
   binário, mas `neve_acumulada_cm` contínuo não é fisicamente válido. O teste foi separado em dois: cobertura/sazonalidade (passa) e
   `test_neve_acumulada_nao_e_negativa`, que **continua falhando** como achado. Sugestão: truncar `snowfall` previsto em zero
   (como a radiação) e documentar, ou registrar em `docs/tratamento.md` que a neve contínua pode ser negativa.

## Observações (sem reprovar)

- Pico de ~3,8 GB de memória no pipeline sobre a previsão (3,4 M de linhas); aceitável em máquina de desenvolvimento, pode pesar em CI pequeno.
- `docs/tratamento.md` e a saída conferem entre si em todos os números testados (528, 448, 790.274, 61.559, 41.682, 896, 4 duplicatas).
- As pendências de leitura da tabela do `CLAUDE.md` (histórico por `data_block_id`, `hours_ahead` 22–45 vs 23–46, preço do dia D-1) seguem para o portão, como o próprio doc declara; o QA verificou que o código segue o que o doc afirma.
- Não revisei segurança (verificador) e não alterei código do PR.

## Revisão 3 — QA do delta

Delta avaliado: `git diff 7569f79..HEAD` (decisão 14: `snowfall` e `total_precipitation` previstos truncados em zero em `tratar_previsao`).
Saída do pipeline regenerada do zero (`--saida` no scratchpad, `saida_qa3`), com `codigo.sha256` e contagens iguais às de `data/processado/`.
Dados lidos como dados (CSV com `usecols`, uma geração de saída por sessão); nada executável veio de `data/extraido/`.

### Status do teste que estava vermelho
`test_neve_acumulada_nao_e_negativa` **passa sem ter sido editado**. `git diff 7569f79 -- tests/funcionais/` contém só acréscimos
(166 linhas inseridas, 0 removidas): os 7 testes novos abaixo e `import numpy`. O achado de código (180 condado-dias com neve acumulada
entre −0,0019 e 0 cm) está resolvido.

### Critérios afetados e testes novos (recalculados direto dos CSV brutos, sem importar funções de tratamento)
| Critério | Teste | Resultado |
|---|---|---|
| (a) negativos no bruto = 36.466 (`snowfall`) e 79.808 (`total_precipitation`), iguais a `contagens.json`; previsão ≥ 0; positivos inalterados; negativos viram 0; nulos mantidos; ruído > −1e-3 | `test_r3_a_negativos_no_bruto_e_truncagem_na_previsao` | passou |
| (b) `previsao_condado` ≥ 0 e igual à média por condado das estações truncadas (489.216 linhas, inclusive condado 12 = média das 112) | `test_r3_b_truncagem_por_estacao_antes_da_media_por_condado` | passou |
| (b) dois condado-horas com estação negativa por coluna: saída = média das truncadas e > média das brutas | `test_r3_b_condado_hora_conferido_contra_o_bruto[snowfall / total_precipitation]` | passou (2) |
| (c) histórico sem negativos e valores idênticos ao bruto (`rain`, `snowfall`, `temperature`, `shortwave_radiation`) | `test_r3_c_historico_sem_negativos_e_nao_alterado` | passou |
| (d) `com_neve` = acumulada ≥ 1 cm; 49,4% em nov–mar com e sem truncagem; nenhum `com_neve` muda; 2.815 de 10.192 condado-dias mudam (máx. 0,0023 cm); 180 negativos sem a truncagem (mín. −0,0019) | `test_r3_d_com_neve_e_contagem_de_inverno_permanecem` | passou |
| (e) decisão 14 e `docs/tratamento.md` citam 36.466, 79.808, 2.815, 10.192, 0,0023, 49,4%, 180, −3,8e-6 e −1,5e-5, todos conferidos com o medido | `test_r3_e_decisao_14_e_doc_batem_com_os_numeros_medidos` | passou |

Observações do QA, sem achado de código:
- Um erro do meu primeiro rascunho: dois testes falharam por escolhas minhas (limiar de mudança 1e-9 contava 2.814 em vez de 2.815, e a
  deduplicação do histórico por chave não bate com as 4 linhas descartadas pela decisão 1). Ajustei os testes novos (piso de ruído 1e-12 e
  exclusão das chaves repetidas do bruto). O código estava certo; nenhum teste antigo foi tocado.
- A reconstrução da neve sem truncagem reproduz exatamente `neve_prev_cm` gravada (atol 1e-9), o que valida a regra de seleção da rodada de D-1.
- A truncagem tem viés positivo pequeno por construção (média das truncadas ≥ média das brutas), já registrado na decisão 14.

### Regressão
- Suíte funcional inteira: **128 passaram, 3 xfail** (os xfail são do PR-01), 1 min 35 s.
- `pytest tests --ignore=tests/funcionais` (suíte do PR e demais): **204 passaram**.

Veredito: APROVADO. O único ressalva da revisão 2 (teste vermelho) foi resolvido e justificado (decisão 14); sem novos achados.

## Revisão 4 — QA do delta

Veredito: APROVADO

Escopo: `git diff f48605a..HEAD` (textos/docstrings, teste unitário novo, merge da main com o PR-03, renumeração da decisão de truncagem de neve de 14 para 15). Não refiz o QA das revisões anteriores nem rodei a suíte inteira.

| Item | Teste | Resultado |
|---|---|---|
| R4-1: referência obsoleta à decisão 14 | `tests/funcionais/test_pr02_funcional.py`: linha 667 agora exige `"## 15. Truncar"`; comentário (506) e nome do teste (652, `test_r3_e_decisao_15_...`) atualizados; nenhuma asserção enfraquecida (a busca ficou mais específica) | corrigido |
| Testes R3/decisão | `-k 'r3 or decisao'` no funcional | 7 passaram |
| Unitário novo e integração | `tests/test_dados_tratamento.py` e `tests/test_dados_integracao.py` (sobre `data/processado` do HEAD, sem regenerar) | 48 passaram |
| Mutação | cópia no scratchpad com `## 15. Truncar` renomeado para `## 15. Cortar` | o teste da linha 667 falha (AssertionError), como esperado |

Observação: o `-k` do pytest filtra todos os arquivos juntos, então os dois arquivos de teste foram rodados em comando separado. Nada de código de produção alterado; nenhum achado novo.
