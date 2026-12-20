# Resultado — H20

Hipótese: [H20](../H20-posicao-liquida-sazonal.md)
Script: [H20-posicao-liquida-sazonal.py](../scripts/H20-posicao-liquida-sazonal.py)
Veredito: INCONCLUSIVA (venda e compra se cumprem; a razão das horas de venda entre maio/23 e maio/22 não chega a 2; o período de jun a ago/2023 não existe nos dados)
Critério aplicado: Confirma se, em maio a agosto de 2023, pelo menos 60% dos dias têm posição líquida negativa (venda) em pelo menos uma das horas das 11h às 14h, pelo menos 95% dos dias têm compra às 20h–5h, e a fração de horas de venda em maio/23 é pelo menos 2 vezes a de maio/22. Refuta se menos de 30% dos dias de maio a agosto de 2023 têm venda líquida às 11h–14h.
Tipo de teste: descritivo, com tempo medido (sem previsão nem erro). Posição líquida da carteira = consumo − produção, em kWh por hora, somando todas as unidades presentes na hora; alvos nulos descartados (decisão H02, 528 linhas).

## Evidência

| Período | Dias | Dias com venda em ao menos uma hora das 11h–14h | Dias com compra em todas as horas 20h–5h | Fração de horas de venda às 11h–14h |
|---|---|---|---|---|
| maio–ago/2022 | 123 | 80,5% | 100% | 76,0% |
| maio/2022 | 31 | 77,4% | 100% | 73,4% |
| maio/2023 (único mês de 2023 no período) | 31 | **96,8%** | **100%** | 94,4% |

- **Venda ao meio-dia:** 96,8% dos dias de maio/23 (limite de confirmação 60%; de refutação, 30%).
- **Compra à noite:** 100% dos dias, tanto pela leitura estrita (todas as horas das 20h às 5h) quanto pela leitura de ao menos uma hora (limite 95%).
- **Razão das frações de horas de venda de maio/23 e maio/22 (11h–14h): 1,29** (limite 2). Sensibilidade, rodada depois da primeira leitura e fora do critério: contando as 24 horas do dia, a fração sobe de 23,0% (5,5 h por dia) para 37,8% (9,1 h por dia), razão **1,64**, também abaixo de 2.
- **Por que a razão fica abaixo de 2:** em maio/22 a carteira já vende em 73% das horas de meio-dia; a fração tem teto de 100%, então duplicar é impossível pela leitura de 11h–14h. A produção média do meio-dia dobrou entre os dois maios (28.329 para 62.855 kWh por hora, com o mesmo número de unidades, 134 linhas por hora) e passa de 3,2 vezes o consumo (razão produção/consumo de 11h–14h: 1,55 em maio–ago/22 e 3,20 em maio/23).
- Dentro de 2022, a fração de dias com venda ao meio-dia vai de 77% (maio) a 87% (junho e julho) e 71% (agosto).

Desvios do desenho:
- **Jun a ago/2023 não existem:** `train.csv` termina em 31/05/2023. O critério fala em maio a agosto de 2023; só maio/23 pôde ser medido. Registrei como impedimento parcial e apliquei os limites do critério ao único mês disponível.
- Uma primeira versão do script descartava as "horas completas" pela moda do número de unidades, o que eliminava meses inteiros (o número de unidades cresce de 61 a 69 ao longo do tempo). Corrigi para usar todas as unidades presentes em cada hora antes de tirar qualquer veredito; o critério não foi alterado.
- A fração de horas de venda foi definida (antes dos resultados) sobre as horas das 11h às 14h; a leitura de 24 horas é sensibilidade posterior.

Limitações:
- O resultado não cobre jun a ago/2023. Um mês só (maio) não testa o verão, que é o foco da hipótese.
- A posição líquida inclui unidades que entram ao longo do tempo (61 a 69); a comparação entre maios usa o mesmo número de unidades (134 linhas por hora).
- A hipótese diz que a carteira é dominada por empresas e que a venda poderia não ocorrer. Os dados mostram o contrário no meio do dia (produção bem acima do consumo); não investiguei por quê.
- Posição líquida não é desbalanço; nada aqui diz algo sobre o custo ou o erro de previsão.

Implicação proposta: descrever na narrativa que, em maio/23, a carteira vende em quase todos os dias ao meio-dia (97%) e compra à noite (100%), e que a produção do meio-dia dobrou entre maio/22 e maio/23. Não afirmar que a fração de horas de venda dobrou. O "risco migra para a produção solar" não foi testado aqui (exigiria erro de previsão, fora do escopo desta hipótese).
