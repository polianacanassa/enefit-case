# H21 — O preço de D é parcialmente previsível às 11h de D-1, o suficiente para identificar quais horas serão caras

Status: aprovada
Grupo: mercado/negócio
Nível: C
Origem: fase 0 (F18): às 11h não se sabe quais horas serão caras, e concentrar precisão nas horas críticas (H08, H23) exige prever também o preço.
Por que importa: Condição para dar mais peso às horas caras de forma prospectiva: se o preço de D não é previsível, a ponderação por preço só vale na avaliação posterior, e H23 perde sentido na produção.
Como testar: Prever o preço horário de D usando só o que existe às 11h de D-1: preços até D-1, `gas_prices.csv` até D-1, previsão do tempo de D (temperatura, vento, radiação, nuvens, `hours_ahead` 22–45) e calendário (dia da semana, feriados da biblioteca `holidays`, ver H11). Modelo simples (por exemplo, regressão com regularização ou árvores) contra dois baselines: preço da mesma hora em D-1 e preço da mesma hora em D-7. Validação temporal, janela de jan–mai/2023, treino até D-2. Métricas: MAE em €/MWh e taxa de acerto das 6 horas mais caras do dia dentro das 8 mais caras previstas.
Confirma se: o modelo reduz o MAE em pelo menos 15% em relação ao melhor baseline e a taxa de acerto das horas mais caras supera a do melhor baseline em pelo menos 10 pontos percentuais.
Refuta se: a redução do MAE é menor que 5% em relação ao melhor baseline, ou a taxa de acerto não supera a do baseline.
Tempo estimado: 4 h | Impacto: médio
Prioridade sugerida: Média: precede o uso prospectivo de preço (H23), mas não bloqueia nada.
Observações: Preço de D não pode ser atributo (vazamento): o teste usa só preço de D-1 e anteriores. O mercado estoniano reflete o preço do gás e o clima do Báltico e dos vizinhos, que os dados não trazem, então o dado provavelmente limita o resultado.
