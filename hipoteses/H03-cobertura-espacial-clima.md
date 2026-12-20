# H03 — Usar só as estações mapeadas a cada condado descarta informação útil, e uma agregação espacial mais ampla do clima (pontos vizinhos ou média nacional ponderada) reduz o erro de produção

Status: aprovada
Grupo: modelagem
Nível: B
Origem: `weather_station_to_county_mapping.csv` tem 112 pontos de grade, dos quais 63 não têm condado (inclusive pontos no mar e na Letônia). Os condados 1, 8 e 13 têm só 1 ponto; o condado 12 (UNKNOWN) não tem nenhum, embora tenha unidade de previsão em `train.csv`. A grade da previsão e do histórico tem os mesmos 112 pontos.
Por que importa: com 1 ponto por condado, a previsão de radiação de D (já com erro de 22–45 h de horizonte) é ruidosa; nuvens se movem e um ponto vizinho pode carregar sinal. Para o condado 12 hoje não há clima local algum. Se confirmada, muda a engenharia de atributos de clima para todas as unidades.
Como testar: validação temporal que simula o relógio (treino até D-2, clima de D só de `forecast_weather` com `hours_ahead` 22–45). Comparar o mesmo modelo de produção com três versões de atributos de clima: (A) média dos pontos mapeados ao condado; (B) média ponderada por distância inversa dos k pontos mais próximos do centróide dos pontos do condado (k a fixar antes, por exemplo 4); (C) A + média nacional dos 112 pontos. Para o condado 12, (A) recebe a média nacional. Métrica: MAE da produção em pelo menos 3 meses de validação de primavera/verão de 2023.
Confirma se: B ou C reduz o MAE de produção em pelo menos 3% em relação a A no agregado, sem piorar mais de 3% em nenhum condado com 3 ou mais pontos.
Refuta se: nenhuma das versões B ou C reduz o MAE agregado em 3% ou mais.
Tempo estimado: 4 h | Impacto: médio
Prioridade sugerida: 4. Depende da H01 (alinhamento temporal) estar resolvida.
Observações: o ganho pode vir só de suavizar ruído (efeito de ensemble) e não de informação espacial; a versão C ajuda a separar. A capacidade instalada não é georreferenciada dentro do condado, então ponderar por capacidade não é possível com os dados.
