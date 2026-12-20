# H11 — Feriados estonianos, sobretudo o Jaanipäev (23–24/jun) e o Natal, reduzem o consumo de forma que dia da semana e temperatura não explicam, e um atributo de feriado reduz o erro nesses dias

Status: aprovada
Grupo: físico/clientes
Nível: B
Origem: observação em `train.csv`: o consumo diário total em 23/06/2022 e 24/06/2022 ficou em 0,74 e 0,69 da mediana móvel de 14 dias, e em 24–25/12/2021 em cerca de 0,83–0,84; 24/02 (Dia da Independência) em cerca de 0,91. O consumo agregado é dominado por empresas (403 GWh de 465 GWh de consumo no período), sensíveis a dias não úteis. Calendário gerado pela biblioteca Python `holidays` (`holidays.country_holidays("EE")`), decisão do portão; a lista de feriados gerada para 2021–2023 deve ser registrada junto com a versão da biblioteca.
Por que importa: o calendário é conhecido com antecedência, portanto o atributo é válido no relógio. Erros grandes e concentrados em poucos dias por ano geram desbalanço relevante; a previsão do Jaanipäev é uma decisão operacional anual.
Como testar: validação temporal com um modelo base (com dia da semana) com e sem um indicador de feriado nacional e de véspera de feriado, ambos obtidos da biblioteca `holidays`. Avaliar o MAE de consumo nos feriados do período de validação e em todos os dias. Como o período tem poucos feriados, usar validação deslizando pelos dois anos (cada feriado previsto com treino só até D-2).
Confirma se: o indicador reduz o MAE de consumo nos dias de feriado em pelo menos 15%, sem piorar o MAE total em mais de 0,5%.
Refuta se: a redução do MAE nos feriados é menor que 5%.
Tempo estimado: 2 h | Impacto: baixo
Prioridade sugerida: 8. Barata e válida no relógio, mas afeta poucos dias por ano.
Observações: com dois anos de dados, cada feriado aparece no máximo duas vezes; o efeito estimado é ruidoso. O Jaanipäev coincide com dias muito longos (produção alta), o que pode amplificar o efeito no consumo líquido de prosumidores. O calendário vem da biblioteca `holidays` (país EE), sem fonte manual: registrar a versão usada e listar os feriados e as vésperas gerados. A biblioteca não foi executada nesta etapa.
