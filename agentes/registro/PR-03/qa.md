# QA — PR-03 (revisão 3)

HEAD testado: `ca9898d9fd83033554452860e182d4144a9be676` (branch `claude/amazing-mendel-r5030k`, após `git fetch origin`; diff `origin/main...` sobre a branch). Dados reais de `data/extraido/` presentes; o executor gravou em diretório temporário do pytest, nunca em `resultados/`.

Veredito: APROVADO

Execução: `pytest tests/funcionais/test_pr03_funcional.py tests/validacao` = 126 passed em 1 min 59 s (os testes funcionais são 87, dos quais 14 usam dados reais). Nenhum achado de severidade alta, média ou baixa funcional. Não alterei `src/`.

## Critérios de aceite
| Critério | Teste | Resultado |
|---|---|---|
| Nenhuma janela usa alvo posterior a D-2 | `test_nenhuma_previsao_usa_alvo_posterior_a_d_menos_2` (lag 48 e 168), `test_lag_menor_que_48h_e_vazamento` (0, 1, 24, 47), `test_verificar_relogio_pega_fonte_adulterada`, `test_real_relogio_sem_vazamento_nos_dados_reais` (fonte = hora exata do lag, <= D-2) | Passou |
| Janelas cobrindo abr–set | `test_janelas_padrao_cobrem_abril_a_setembro_e_nao_se_sobrepoem`, `test_real_janelas_cobrem_abril_a_setembro_nos_dados` (7 janelas, J1 em 2022-04-01, meses 4–9 no parquet) | Passou |
| Métricas reproduzíveis | `test_metricas_reproduziveis_sinteticas`, `test_real_metricas_reproduziveis_duas_execucoes_identicas` (JSON byte a byte e parquet iguais em duas execuções), `test_real_metricas_batem_com_json_versionado` | Passou |
| Formato do item 5 validado | `test_formato_colunas_ordem_e_tipos`, `test_validar_formato_rejeita` (10 quebras), `test_real_executar_gera_parquet_no_formato_e_nao_toca_resultados` | Passou |
| Item 4: duas linhas de base, registrar e escolher a melhor | `test_escolhe_168_...`, `test_escolhe_48_...`, `test_empate_escolhe_menor_lag_deterministico`, `test_real_parquet_contagens_batem_com_json_e_documentacao` | Passou |
| Item 3: MAE geral, por is_consumption e por segmento; erro em € = abs(erro) × preço ÷ 1000, preço só na avaliação | `test_erro_em_euros_formula_e_unidade`, `test_preco_so_na_avaliacao_nao_altera_previsao`, `test_metricas_geral_por_is_consumption_e_por_segmento`, `test_real_erro_em_euros_pico_e_preco_negativo` | Passou |
| Item 1: leitura descarta os 528 nulos da troca | `test_real_leitura_descarta_exatamente_os_nulos_da_troca`, `test_real_nulos_sao_03h_dos_4_dias_de_troca` | Passou |

### Mudanças da revisão 3 (testes novos)
| Mudança | Teste | Resultado |
|---|---|---|
| Escolha só nas primeiras ceil(n/2) janelas, avaliação nas demais | `test_escolha_usa_so_primeiras_ceil_n_meio_janelas_e_avaliacao_as_demais` (série em que o lag 168 vence na escolha e o 48 vence na avaliação: a escolha segue a primeira metade), `test_particao_escolha_avaliacao_para_varios_n` (n = 2, 4, 5), `test_uma_janela_escolha_e_avaliacao_coincidem`, `test_mae_escolha_e_avaliacao_batem_com_calculo_independente` | Passou |
| JSON com `janelas_escolha`, `janelas_avaliacao`, `mae_kwh_escolha`, `mae_kwh_avaliacao` | `test_real_json_tem_escolha_separada_e_pico` (J1–J4 / J5–J7; o lag escolhido tem o menor MAE na escolha e também na avaliação: 168 com 67,6 e 73,2 contra 88,9 e 92,8) | Passou |
| `prever_lag` rejeita chave duplicada | `test_prever_lag_rejeita_chave_duplicada` (lag 48 e 168), `test_mesma_hora_em_segmentos_diferentes_nao_e_duplicata` (sem falso positivo) | Passou |
| `fim_dados` anterior ao último corte | `test_fim_dados_anterior_ao_ultimo_corte_levanta_erro`, `test_fim_dados_igual_ao_ultimo_corte_e_aceito` (limite) | Passou |
| Guarda de nulos em março e outubro | `test_nulos_aceitos_nos_quatro_dias_reais_de_troca` (2021-10-31, 2022-03-27, 2022-10-30, 2023-03-26), `test_nulos_fora_da_troca_levantam_erro_inclusive_perto_dela` (domingo não último de março e outubro, domingo de abril, hora 02h no dia certo, dia seguinte, último domingo de novembro), `test_nulo_da_troca_junto_com_nulo_indevido_levanta_erro` | Passou |
| Validador aceita subconjunto ordenado | `test_validador_aceita_subconjuntos_ordenados_com_indice_arbitrario`, `test_validador_continua_rejeitando_subconjunto_desordenado_ou_com_duplicata`, `test_real_validador_aceita_subconjunto_do_parquet` | Passou |
| `erro_eur_total_sem_pico` | `test_erro_eur_total_sem_pico_limite_exato_nulo_e_negativo` (4000 exato sai, 3999,99 entra, preço nulo não soma, negativo entra), `test_erro_eur_total_sem_pico_em_todas_as_tabelas_e_igual_ao_total_sem_pico`, `test_real_sem_pico_bate_com_parquet` | Passou |

## Casos extremos
| Caso | Comportamento esperado | Obtido | Passou? |
|---|---|---|---|
| Segmento que aparece sem histórico | Sem previsão até existir a hora-fonte (corte + lag) | Primeira previsão em início + lag (168 h e 48 h); 50 segmentos novos conferidos nos dados reais | Sim |
| Segmento que some | Nenhuma previsão depois do último alvo, sem NaN | Confirmado em sintético e nos dados reais | Sim |
| Dia de troca de horário, hora nula | Nulo só às 03h do último domingo de março e outubro é descartado; qualquer outro nulo é erro; buraco não contamina vizinhas | Confirmado (4 datas reais, 7 casos recusados); 03h faltante deixa só a previsão cuja fonte é essa hora sem resultado | Sim |
| Hora duplicada (outubro) | ValueError em `ler_alvo` e em `prever_lag` | Confirmado | Sim |
| Previsão do tempo ausente para um condado | Fora do escopo (sem clima neste PR) | Não aplicável; baseline não depende de clima | Sim (n/a) |
| Condado 12 (sem estação) | Aparece na saída, sem previsão nula | Presente nos dados reais e no sintético | Sim |
| Primeiros dias sem dados | Sem previsão antes de início + lag | Primeira previsão em 2022-04-08 (lag 168) | Sim |
| Pico de preço (4.000 €/MWh em 2022-08-17 18h) | erro_eur = abs(erro) × 4; total reportado com e sem pico | Confirmado; total sem pico menor que o total | Sim |
| Preço negativo | erro_eur negativo (custo líquido), formato aceita | Confirmado (sintético e dados reais, `erro_eur <= 0`) | Sim |
| Hora sem preço | erro_eur nulo, kWh intacto, contado em `n_sem_preco` | 2.990 linhas reais, todas em 2023-05-31 a partir da 01h | Sim |
| Preços duplicados | ValueError | Confirmado | Sim |
| Contagens de referência | 1.367.540 alvos nas janelas; 1.362.340 previstas (lag 168) e 1.365.544 (lag 48) | Iguais | Sim |

## Observações (não bloqueiam)
- Dois testes meus falharam na primeira execução por erro do próprio teste (série sintética mal montada e comparação de datetime com texto em `isin`); corrigi os testes. Não houve falha do código.
- Em `resultados/` existe `previsoes_baseline.parquet` ignorado pelo Git (esperado); o QA não escreveu lá.
- Não coube testar clima, previsão ausente por condado nem painel: fora do escopo do PR-03.
