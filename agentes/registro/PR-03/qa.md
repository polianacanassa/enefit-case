# QA — PR-03

Veredito: APROVADO

HEAD testado: e1c5359 (branch claude/amazing-mendel-r5030k, sincronizada com origin). Testes em
`tests/funcionais/test_pr03_funcional.py`: 58 testes (47 sintéticos e 11 com dados reais, estes com skip se
`data/extraido/` não existir). Resultado: 58 passaram. O executor foi rodado duas vezes em diretório temporário
(`--saida`), sem gravar em `resultados/`. A suíte completa leva cerca de 2 min por causa dessas duas execuções
sobre ~1,4 milhão de linhas. Nenhum arquivo em `src/` foi alterado.

## Critérios de aceite
| Critério | Teste | Resultado |
|---|---|---|
| Nenhuma janela usa alvo posterior a D-2 | `test_nenhuma_previsao_usa_alvo_posterior_a_d_menos_2` (lags 48 e 168, e valor previsto = alvo exato de lag h antes); `test_lag_menor_que_48h_e_vazamento` (0, 1, 24, 47); `test_verificar_relogio_pega_fonte_adulterada`; `test_real_relogio_sem_vazamento_nos_dados_reais` (7 janelas reais, as duas linhas de base) | Passou |
| Janelas cobrindo abr–set | `test_janelas_padrao_cobrem_abril_a_setembro_e_nao_se_sobrepoem`; `test_janelas_crescentes_historico_cresce`; `test_real_janelas_cobrem_abril_a_setembro_nos_dados` (meses 4–9 presentes no parquet; 7 janelas, J1 em 2022-04-01) | Passou |
| Métricas reproduzíveis | `test_metricas_reproduziveis_sinteticas`; `test_real_metricas_reproduziveis_duas_execucoes_identicas` (JSON idêntico byte a byte e parquet idêntico); `test_real_metricas_batem_com_json_versionado` (JSON gerado = `resultados/baseline_metricas.json` versionado) | Passou |
| Formato do item 5 | `test_formato_colunas_ordem_e_tipos`; `test_validar_formato_rejeita` (10 violações: coluna faltando, ordem das colunas, hora 24, chave duplicada, linhas fora de ordem, erro_kwh e erro_eur inconsistentes, nulo em kWh, is_consumption=2, data fora da meia-noite); `test_formato_aceita_subconjunto_ordenado`; `test_real_executar_gera_parquet_no_formato_e_nao_toca_resultados` | Passou |
| Leitura sem os 528 nulos | `test_real_leitura_descarta_exatamente_os_nulos_da_troca` (528 nulos, len = bruto − 528, sem duplicata); `test_real_nulos_sao_03h_dos_4_dias_de_troca` (2021-10-31, 2022-03-27, 2022-10-30, 2023-03-26) | Passou |
| Baseline lag 168 h e 48 h; escolha da melhor | `test_escolhe_168_...` (padrão semanal), `test_escolhe_48_...` (tendência), `test_empate_escolhe_menor_lag_deterministico`; real: JSON traz as duas coberturas e a escolhida é a de menor MAE nas linhas comuns | Passou (real: escolhido 168 h, MAE comum 69,99 vs 90,56 kWh; 168 h vence 7 de 7 janelas) |
| Erro em euros = abs(erro_kwh) × preço ÷ 1000 | `test_erro_em_euros_formula_e_unidade` (100 kWh × 50 €/MWh = 5 €); `test_preco_so_na_avaliacao_nao_altera_previsao`; `test_real_erro_em_euros_pico_e_preco_negativo` (confere em todas as linhas do parquet) | Passou |
| MAE geral, por is_consumption, por segmento | `test_metricas_geral_por_is_consumption_e_por_segmento`; `test_real_parquet_contagens_batem_com_json_e_documentacao` (MAE e total em € do JSON = recalculado do parquet) | Passou |
| Contagens de referência | n_alvo = 1.367.540; previstas 1.362.340 (168 h) e 1.365.544 (48 h); 2.990 linhas sem preço; 16 condados incluindo o 12 | Batem com `resultados/FORMATO.md` |

## Casos extremos
| Caso | Comportamento esperado | Obtido | Passou? |
|---|---|---|---|
| Segmento que aparece sem histórico | Sem previsão até existir a hora-fonte (7 d com 168 h, 2 d com 48 h); sem efeito nos outros segmentos | Primeira previsão do segmento novo = início + lag; nos dados reais vale para os segmentos novos | Sim |
| Segmento que some | Nenhuma previsão depois do último alvo; sem NaN | Correto (sintético e real) | Sim |
| Dia de troca de horário, hora nula | Linha descartada na leitura; só a hora com fonte ausente fica sem previsão, vizinhas intactas | 03h sem previsão (lag 168 h em 04-03 e lag 48 h em 03-29) e 02h/04h normais | Sim |
| Nulo fora das 03h dos dias de troca | ValueError (não descarta em silêncio) | ValueError nos 3 casos (hora 04h, dia anterior, maio) | Sim |
| Hora duplicada (outubro) | Falha explícita | ValueError "duplicado" em `ler_alvo` (nos dados reais não há duplicata) | Sim |
| Hora sem preço | `preco_eur_mwh` e `erro_eur` nulos; kWh preservado; contagem em `n_sem_preco`; formato válido | Correto; nos dados reais, 2.990 linhas, todas de 2023-05-31 com hora ≥ 1 | Sim |
| Preços duplicados | ValueError | ValueError | Sim |
| Preço negativo | `erro_eur` negativo (custo líquido), documentado; formato aceita | Correto (sintético; real: `erro_eur` ≤ 0 em todas as horas de preço negativo) | Sim |
| Pico de 4.000 €/MWh | Euros = erro × 4; total com e sem pico separados | Correto (sintético: 63 € total vs 23 € sem pico; real: 2022-08-17 18h confere) | Sim |
| Previsão do tempo ausente / condado 12 sem estação | Fora do escopo (sem clima); a linha de base não deve quebrar com o condado 12 | Condado 12 presente, sem NaN em previsto | Sim |
| Primeiros dias sem dados de cliente | Sem previsão antes de existir a fonte | Primeira previsão em 04-08 com lag 168 h | Sim |
| Janela de 1 dia; cortes fora de ordem ou repetidos | Janela válida; ValueError | Correto | Sim |
| Empate entre os lags | Escolha determinística (menor lag) | 48 h | Sim |

## Achados
Nenhum bloqueante. Observações (não são defeitos):
1. (Informativo) Dados reais: `meses_cobertos` do JSON lista os 12 meses. Abr–set só existe em 2022 (os dados começam em 2021-09), então a cobertura de verão é de uma única estação, como o próprio código já registra.
2. (Informativo) A escolha da melhor linha de base e a avaliação usam as mesmas janelas. Já documentado no código e no FORMATO.md, para o PR-04 separar.
3. (Informativo) Erro em euros da última janela cobre um dia a menos que o MAE em kWh (2.990 linhas sem preço). Documentado e coberto por teste.
4. (Informativo) A suíte funcional leva cerca de 2 min por rodar o executor duas vezes sobre os dados reais; sem os dados ela leva cerca de 2 s.
5. Cobertura não exercida (fora do escopo do PR-03): dia de troca de horário no preço (a hora das 02h CET que falta em março) é do módulo de preços e do PR-02, só o efeito das horas sem preço foi testado aqui.
