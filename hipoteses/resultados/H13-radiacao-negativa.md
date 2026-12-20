# Resultado — H13

Hipótese: [H13](../H13-radiacao-negativa.md)
Script: [H13-radiacao-negativa.py](../scripts/H13-radiacao-negativa.py)
Veredito: REFUTADA
Critério aplicado: Confirma se ≥99% dos negativos têm magnitude ≤1 Wh/m², todos ocorrem com vizinhança (±1 h) de radiação ≤5 Wh/m², e truncar em zero muda a correlação com a produção por kW em menos de 0,001. Refuta se >1% dos negativos têm magnitude >1 Wh/m², ou algum ocorre com vizinhança diurna (>50 Wh/m²), ou truncar muda a correlação em 0,001 ou mais.
Tipo de teste: dados (relógio dos dados não se aplica; a previsão usa o horizonte de 22–45 h na parte da correlação).

Evidência:

| Coluna | Negativos | Magnitude máx. | >1 Wh/m² | Vizinhança ≤5 | Vizinhança >50 |
|---|---|---|---|---|---|
| previsão `surface_solar_radiation_downwards` | 41.682 | 0,33 | 0 | 35.405 (85%) | 2 |
| previsão `direct_solar_radiation` | 61.559 | 0,77 | 0 | 45.677 (74%) | 6.986 (11%) |
| histórico (3 colunas) | 0 | — | — | — | — |

- Os dois critérios de magnitude e de correlação passam. Todos os negativos têm magnitude abaixo de 1 Wh/m² e truncar em zero muda a correlação em 0,000000 nas quatro séries (previsão 0,950 e 0,873; histórico 0,952 e 0,959).
- O critério de vizinhança falha, e é a falha que refuta. "Todos com vizinhança ≤5" não vale (15–26% fora). Há 6.986 negativos de `direct_solar_radiation` e 2 de `surface_solar_radiation_downwards` com vizinhança >50.
- Dos 6.986 casos de radiação direta, 5.772 (83%) têm o outro vizinho ≤5, ou seja, são bordas de nascer e pôr do sol. 358 têm os dois vizinhos >50 (meio do dia), com magnitude de até 0,67. Os dois casos de `surface_solar_radiation_downwards` também são bordas (vizinho 0 de um lado, 50 e 55 do outro).
- O histórico não tem nenhum negativo. Só a previsão tem.
- Os 2 nulos da previsão estão em (59,7; 23,7), rodada de 11/08/2022 02:00, `hours_ahead` 3 e 4, fora da janela 22–45 h.

Desvios do desenho:
- A correlação usa média nacional das estações e produção por kW agregada (soma da produção ÷ soma da capacidade de D-2), sem mapeamento estação→condado. O motivo é que o mapeamento tem condados vazios e o teste só compara bruto contra truncado.
- Para a previsão tomei, por estação e hora-alvo, a rodada mais recente com `hours_ahead` entre 22 e 45.
- Acrescentei um diagnóstico das bordas do dia, fora do desenho. Ele não altera o veredito.

Limitações:
- A vizinhança de ±1 h na hora do nascer ou do pôr do sol é inerentemente alta num lado. O critério "vizinhança ≤5" e "refuta se vizinhança >50" não distingue borda de meio do dia, e a refutação vem em grande parte dessa borda. Este registro não altera o critério.
- Os 358 casos de meio do dia têm magnitude abaixo de 0,7 Wh/m². Não há sinal de erro de acumulação grande, mas o teste não prova a origem do ruído.
- A correlação nacional agregada não mostra efeito da truncagem, mas não cobre séries por condado.

Implicação proposta: truncar a radiação da previsão em zero é seguro (correlação e magnitude), e deve ir para o tratamento dos dados. Os 2 nulos podem ser imputados pela hora vizinha ou a linha descartada, e ficam fora da janela 22–45 h. A justificativa do tratamento deve citar que o ruído é de até 0,8 Wh/m². Se o critério for revisto, o mais coerente é separar bordas do dia dos casos de meio do dia.
