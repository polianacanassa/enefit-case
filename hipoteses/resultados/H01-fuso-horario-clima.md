# Resultado — H01

Hipótese: [H01](../H01-fuso-horario-clima.md)
Script: [H01-fuso-horario-clima.py](../scripts/H01-fuso-horario-clima.py)
Veredito: CONFIRMADA (só para o clima medido no inverno; previsão e verão não têm deslocamento)
Critério aplicado: Confirma se, em pelo menos 1 das 4 células, o melhor deslocamento é diferente de zero (superando o zero em ≥0,01) e é o mesmo nos dois anos da célula. Se inverno e verão diferirem em exatamente 1 h, indica troca de horário tratada de forma inconsistente. Refuta se o melhor deslocamento é zero em ambas as estações, para previsão e medido.
Tipo de teste: alinhamento de atributo, com tempo medido. A previsão usa `hours_ahead` 22–45 (relógio dos dados).
Convenção: deslocamento s pareia o alvo em t com a radiação em t+s.

Evidência (correlação de Pearson, produção por kW × radiação por condado e hora; melhor deslocamento pela regra de desempate):

| Base | Regime | Ano | s=−1 | s=0 | s=+1 | Melhor |
|---|---|---|---|---|---|---|
| previsão | inverno | 2021–22 | 0,661 | **0,718** | 0,641 | 0 |
| previsão | inverno | 2022–23 | 0,568 | **0,620** | 0,541 | 0 |
| previsão | verão | 2022 | 0,834 | **0,871** | 0,807 | 0 |
| previsão | verão | 2023 (abr–mai) | 0,820 | **0,857** | 0,785 | 0 |
| medido | inverno | 2021–22 | 0,482 | 0,643 | **0,704** | **+1** |
| medido | inverno | 2022–23 | 0,410 | 0,562 | **0,614** | **+1** |
| medido | verão | 2022 | 0,834 | **0,876** | 0,811 | 0 |
| medido | verão | 2023 (abr–mai) | 0,822 | **0,867** | 0,798 | 0 |

- Na célula medido × inverno, o melhor é +1 h nos dois anos, com ganho de 0,061 e 0,053 sobre o zero (regra: ≥0,01). O mesmo resultado sai com amostra fixa (radiação sem deslocamento >0).
- O medido tem +1 h no inverno e 0 no verão, uma diferença de exatamente 1 h entre estações, o caso que o critério lê como troca de horário tratada de forma inconsistente.
- A previsão não mostra deslocamento em nenhuma estação. Os valores de verão (0,871 e 0,876) reproduzem a fase 0 (0,875 e 0,877).
- Os deslocamentos de ±2 e ±3 h são todos piores, em todas as células, e os dois lados do pico caem de forma simétrica, sem platô.

Desvios do desenho:
- Condado 12 não tem estação no `weather_station_to_county_mapping.csv` (49 de 112 estações mapeadas, 15 condados), então fica fora da correlação. O pareamento por estação usa latitude e longitude arredondadas a 0,1°, porque o mapeamento traz valores como 58,49999.
- Para a previsão, cada estação e hora-alvo usa a rodada mais recente dentro de `hours_ahead` 22–45, e o deslocamento é aplicado sobre essa série combinada, não rodada a rodada.
- "Só horas com radiação positiva" foi aplicado à radiação já deslocada (principal); a amostra fixa vai como sensibilidade. As duas coincidem.
- A correlação junta todos os condado-horas do período da célula. O ano de verão de 2023 cobre só abril e maio, porque os dados terminam em 31/05/2023.
- Tempo medido e janelas pré-definidas: nenhum.

Limitações:
- O teste não diz qual base está errada. Só mostra que, no inverno, o alvo casa melhor com o clima medido uma hora à frente, e que isso não se repete na previsão nem no verão.
- A orientação dos painéis (explicação alternativa da hipótese) desloca o pico das duas bases do mesmo jeito, e a previsão fica em zero, o que a enfraquece. O teste não a exclui.
- Radiação de inverno é baixa, e a correlação dessa estação é menor (0,56–0,72). O ganho de 0,05–0,06 pode vir de poucas horas de sol por dia.
- A corrida das 30 combinações de deslocamento não tem correção para múltiplas comparações, mas a regra de ≥0,01 e a repetição em dois anos limitam o risco.

Implicação proposta: não corrigir nada automaticamente (portão humano). Levar ao portão: (1) conferir a convenção de hora de `historical_weather.csv` no inverno; (2) se confirmada, uma correção de +1 h só no medido de inverno, tratada como tarefa de PR; (3) o atributo de clima medido (D-2 a D-1) entra no modelo com cuidado enquanto a regra não for definida. H03, H05, H07 e H12 que usem previsão podem seguir sem ressalva; as que usam o medido, não.
