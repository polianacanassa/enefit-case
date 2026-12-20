# H12 — A previsão de radiação para D (horizonte 22–45 h) tem viés sistemático corrigível com o histórico observado até D-1 10h, e a correção reduz o erro de produção

Status: aprovada
Grupo: modelagem
Nível: B
Origem: estrutura das bases: `forecast_weather.csv` traz `surface_solar_radiation_downwards` e `direct_solar_radiation` com `hours_ahead` de 1 a 48 (rodada das 00 UTC, todos os 637 blocos presentes), e `historical_weather.csv` traz `shortwave_radiation`, `direct_solar_radiation` e `diffuse_radiation` observados nos mesmos 112 pontos, sem horas faltando, até D-1 10h. Modelos numéricos tendem a errar de forma persistente a cobertura de nuvens baixas em certas situações (por exemplo, nevoeiro e estratos de inverno no Báltico), o que sugere viés corrigível.
Por que importa: a previsão do tempo é a principal fonte de incerteza da produção de D. Se houver viés estável (por ponto, mês e hora), uma correção estatística usando o histórico recente é barata e melhora todas as unidades. Se não houver, o esforço deve ir para outro lado (por exemplo, ponderação espacial, H03).
Como testar: para horas em que previsão e observação coexistem no passado, medir o viés da previsão com horizonte 22–45 h contra `shortwave_radiation` observado, por ponto de grade, mês e hora do dia. Construir uma correção que use apenas pares previsão-observação já conhecidos às 11h de D-1 (observações até D-1 10h, previsões de rodadas anteriores) e comparar, em validação temporal, o MAE de produção do modelo com radiação prevista bruta e com radiação corrigida.
Confirma se: o viés médio da previsão em horas de dia é diferente de zero em mais de 10% da radiação média observada em pelo menos metade dos pontos mapeados, e a correção reduz o MAE de produção em pelo menos 2%.
Refuta se: o viés médio é menor que 5% da radiação média na maioria dos pontos, ou a correção não reduz o MAE de produção.
Tempo estimado: 4 h | Impacto: médio
Prioridade sugerida: 5. Depende de H01 (as duas bases precisam estar alinhadas no tempo antes de calcular viés) e verifica se as duas variáveis de radiação são comparáveis (unidades e acumulação podem diferir: a previsão pode ser acumulada na hora anterior).
Observações: risco de vazamento: a correção não pode usar observações posteriores a D-1 10h nem a própria observação de D. Comparar a previsão com o histórico é também uma forma de medir quanto do erro de produção vem do tempo e quanto do modelo; usar a observação de D como atributo seria um "oráculo", útil só como teto de desempenho, nunca como modelo.
