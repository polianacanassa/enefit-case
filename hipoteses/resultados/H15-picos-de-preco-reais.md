# Resultado — H15

Hipótese: [H15](../H15-picos-de-preco-reais.md)
Script: [H15-picos-de-preco-reais.py](../scripts/H15-picos-de-preco-reais.py)
Veredito: CONFIRMADA (os picos ficam no dado)
Critério aplicado: Confirma se todas as horas acima de 1.000 €/MWh caem em dias cujo preço médio diário é pelo menos 2 vezes a mediana móvel de 30 dias ou que têm fonte externa verificável, e nenhuma é isolada (preço acima de 5 vezes a média das horas vizinhas) sem fonte; nesse caso os picos ficam no dado. Refuta se existe pelo menos uma hora acima de 1.000 €/MWh isolada sem fonte externa e sem elevação do dia.
Tipo de teste: dados (tempo medido). Horas em CET/CEST, como no arquivo; a hora local da Estônia é +1 h (decisão H27).

## Evidência

Só 2 horas passam de 1.000 €/MWh, em 2 dias:

| Hora (arquivo, CET) | Hora local | Preço | Razão às vizinhas | Preço médio do dia | Mediana dos 30 dias anteriores | Dia / mediana | Gás no dia (média mín/máx) | Gás, média dos 7 dias anteriores |
|---|---|---|---|---|---|---|---|---|
| 2021-12-07 07:00 | 08:00 | 1.000,07 | 1,54 | 469,0 | 142,5 | 3,29 | 88,0 | 87,5 |
| 2022-08-17 17:00 | 18:00 | 4.000,00 | 5,33 | 682,1 | 258,4 | 2,64 | 242,5 | 195,8 |

- **Elevação do dia:** as duas horas caem em dias com preço médio de pelo menos 2 vezes a mediana móvel dos 30 dias anteriores (3,29 e 2,64). Nos dois dias o preço já vinha subindo (7/12/2021: de 148 para 290 e 469 €/MWh em 2 dias; 17/08/2022: de 479 para 682 €/MWh) e várias horas do dia ficam entre 650 e 750 €/MWh.
- **Isolamento:** a hora de 1.000,07 não é isolada (1,54 vez as vizinhas). A de 4.000 € é a única acima de 5 vezes as vizinhas (5,33) e tem fonte externa: a Autoridade de Concorrência da Estônia analisa o preço de 4.000 €/MWh de 17/08/2022 nas horas das 18h às 19h locais, o que coincide com a hora 17:00 CET do arquivo (+1 h). Essa fonte é a registrada em H02; não reabri o documento nesta execução.
- **Gás:** no dia do pico de agosto o gás está 24% acima da média dos 7 dias anteriores (242,5 contra 195,8); em dezembro de 2021 o gás está estável (88,0 contra 87,5). O gás não explica o pico em si, mas o contexto é de preços de energia altos na crise.
- **Preço zero ou negativo:** 36 horas (29 negativas, 7 de zero) em 10 dias. Concentram-se em abril e maio de 2023 (33; a primeira versão deste arquivo dizia 32 por um erro de soma, corrigido na revisão do PR-05, e as 36 horas e os 3 de 31/12/2022 não mudam) e em 31/12/2022 (3), 26 delas em sábado ou domingo e a maioria entre 11h e 16h locais, com mínimo de −10,06 €/MWh em 28/05/2023 (domingo, 11h–14h CET). Os poucos casos fora do meio-dia são de madrugada (zero em 13/04/2023 às 01h–02h CET; 31/12/2022 às 03h–04h e 07h CET).

Desvios do desenho:
- "Mediana móvel de 30 dias": usei a mediana dos 30 dias anteriores ao dia (sem o próprio dia), definida antes de ver os números. Como sensibilidade, a mediana centrada nos 30 dias dá razões de 2,57 e 1,83. Com essa variante, a hora de 17/08/2022 fica abaixo de 2; ela passa pelo critério pela fonte externa.
- Não usei a análise do regulador da bolsa nem a mensagem do Nord Pool como leitura nova: aproveitei o que H02 e H27 já estabeleceram (o pico às 17:00 CET corresponde a 18:00 local).

Limitações:
- A hora de 7/12/2021 não tem fonte externa verificada; passa só pela elevação do dia e porque as vizinhas são muito altas (650 €/MWh).
- A verificação de vento e sol nas horas negativas não foi feita (o teste mostra baixa demanda por padrão de dia e hora, não mede geração).
- Só há 2 horas acima do limite: a conclusão vale para esses 2 casos.

Implicação proposta: manter os dois picos no dado, sem tratá-los como outlier. Para a H08, o custo proxy deve conviver com eles (a hora de 4.000 € pesa muito no custo); reportar o custo com e sem essa hora.
