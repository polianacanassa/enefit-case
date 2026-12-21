# QA — PR-04

## Revisão 1 — QA do delta

Escopo: `prever(D)` com dia com alvo e sem alvo, `validar_formato`, contrato `treinar(dados_dir, ate)` (312afbe..HEAD, branch `claude/compassionate-dirac-8j0pcq`). Não rodei a avaliação completa nem a suíte inteira, não alterei código de produção e não fiz commit.

Veredito: APROVADO COM RESSALVAS

Execução: `python -I -m pytest tests/funcionais/test_pr04_funcional.py` a partir de outra pasta, com `data/processado/` real e `n_arvores=20`: 19 passed em cerca de 35 s. As ressalvas são o ponto fraco R1-2 (confirmado) e dois achados menores.

### Critérios de aceite
| Critério | Teste | Resultado |
|---|---|---|
| `prever(D)` com alvo: sem nulos, passa em `validar_formato`, esquema do baseline | `test_dia_com_alvo_sem_nulos_e_formato`, `test_dia_com_alvo_mesmo_esquema_do_baseline` (colunas, dtypes iguais a `previsoes_baseline.parquet`; chave e ordem iguais quando o baseline cobre o dia) | Passou |
| `prever(D)` sem alvo: `real_kwh`, `erro_kwh`, `erro_eur` nulos juntos; `previsto_kwh` sem nulo; formato aceita; mesma previsão com e sem o alvo de D | `test_dia_sem_alvo_nulos_juntos_e_aceito` (previsão idêntica bit a bit, mesma chave) | Passou |
| `validar_formato` aceita nulo só em alvo/erro e continua recusando o resto | `test_validar_formato_recusa` (previsto nulo, nulo só em `erro_kwh`, nulo só em `real_kwh`, `erro_kwh` errado, `erro_eur` errado), `test_validar_formato_recusa_duplicada_e_desordem` | Passou |
| `treinar(dados_dir, ate)`: `ate` obrigatório | `test_treinar_sem_ate_falha` (TypeError) | Passou |
| `prever` recusa modelo com `ate` > D-2 | `test_prever_recusa_modelo_com_ate_maior_que_d_menos_2` | Passou |
| Erro em euros no `prever` | `test_erro_eur_preco_negativo_e_pico` | Passou |

### Casos extremos
| Caso | Comportamento esperado | Obtido | Passou? |
|---|---|---|---|
| Troca de horário de outubro (2022-10-30) e março (2023-03-26) | 23 horas, sem a 03h, sem chave duplicada, formato válido | Como esperado | Sim |
| Dia sem foto de clientes de D-2 (2021-09-01, 2021-09-02) | Erro claro | `ValueError` "sem foto do cliente em ..." | Sim |
| Segmento some da foto de D-2 | Sai da grade (-48 linhas), sem quebra | Como esperado | Sim |
| Dia além do fim dos dados (2023-06-01, 2023-06-02) | Previsão sem alvo ou erro claro | A foto de clientes acaba em 2023-05-29, então o último D com foto de D-2 é 2023-05-31 (que tem alvo). Os dois dias recusam com `ValueError` claro. O caso "sem alvo" foi exercitado cortando o alvo de 2023-05-31 | Sim (ver achado Q1) |
| Preço negativo (2022-12-31 04h, -0,04 €/MWh) | `erro_eur` = abs(erro) × preço ÷ 1000, negativo, sem quebra | Fórmula confere | Sim |
| Pico de 4.000 €/MWh (2022-08-17 18h) | Fórmula confere e `erro_eur` ≥ 0 | Como esperado | Sim |
| Arquivo de avaliação com alvo nulo em `gravar()` (R1-2) | Ideal: recusar | `gravar()` aceita 300 linhas com alvo e erros nulos e grava o arquivo | Não (confirma o achado, ver R1-2) |

### Achados
| # | Severidade | Descrição | Evidência |
|---|---|---|---|
| R1-2 (confirmado) | média | `gravar()` e `validar_formato` aceitam arquivo de avaliação com `real_kwh`, `erro_kwh` e `erro_eur` nulos. A validação não distingue produção de avaliação. Apenas relato, sem correção. | `test_ponto_fraco_r1_2_gravar_aceita_alvo_nulo` (passa porque documenta o comportamento atual; deve ser invertido quando for corrigido) |
| Q1 | baixa | Nos dados reais não existe dia "sem alvo além do fim": a foto de clientes termina em 2023-05-29 e os preços em 2023-05-31 00h. A previsão sem alvo só é testável cortando o alvo de um dia que o tem. Os preços de D além do fim não existem, então `erro_eur` seria nulo de qualquer modo. | `test_alem_do_fim_dos_dados` |
| Q2 | baixa | `prever` recusa o modelo com `ate` > D-2 com mensagem correta ("só vale alvo até"), mas o modelo global `_ULTIMO` é usado por padrão; quem chama `prever` sem `modelo` depende do último `treinar` feito. O contrato está documentado, apenas observação. | `modelo.py` (`_ULTIMO`) |

Arquivos: `tests/funcionais/test_pr04_funcional.py` (novo).
