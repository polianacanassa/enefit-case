# H15 — Os picos de preço (4.000 €/MWh em 17/08/2022) são eventos reais, e não erro de dados

Status: aprovada
Grupo: dados
Nível: C
Origem: fase 0 (F7): o preço vai de −10 a 4.000 €/MWh, com o pico em 17/08/2022, durante a crise de energia, e 36 horas com preço zero ou negativo. O regulador analisou o evento (ver fontes em H02).
Por que importa: Decide se os picos ficam como estão ou saem como outlier. Tirar um evento real subestima o custo de desbalanço (H08); manter um erro distorce atributos de preço.
Como testar: Listar todas as horas com preço acima de 1.000 €/MWh e abaixo de 0 em `electricity_prices.csv`. Para cada hora acima de 1.000, calcular a razão entre o preço e a média das duas horas vizinhas e entre o preço médio do dia e a mediana móvel de 30 dias. Cruzar cada dia com a análise do regulador e as mensagens da bolsa já citadas em H02 e com `gas_prices.csv` (preço do gás nos dias anteriores). Para os preços zero ou negativos, verificar se ocorrem em horas de baixa demanda e muito vento ou sol.
Confirma se: todas as horas acima de 1.000 €/MWh caem em dias cujo preço médio diário é pelo menos 2 vezes a mediana móvel de 30 dias ou que têm fonte externa verificável, e nenhuma é isolada (preço acima de 5 vezes a média das horas vizinhas) sem fonte; nesse caso os picos ficam no dado.
Refuta se: existe pelo menos uma hora acima de 1.000 €/MWh isolada (acima de 5 vezes a média das horas vizinhas) sem fonte externa e sem elevação do dia; essa hora é tratada como erro e documentada.
Tempo estimado: 1,5 h | Impacto: médio
Prioridade sugerida: Decisão simples de limpeza; precisa de H02 para saber a hora local do pico.
Observações: Fonte externa citada em H02 (Konkurentsiamet) é a referência. Usar só `electricity_prices.csv` não distingue erro de evento real: o cruzamento com fontes é parte do critério.
