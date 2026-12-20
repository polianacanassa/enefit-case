# H20 — Na primavera e no verão a carteira vende ao meio-dia e compra à noite, e o risco da previsão migra para a produção solar

Status: aprovada
Grupo: mercado/negócio
Nível: C
Origem: fase 0 (F16): a produção da carteira passou de 42% do consumo em maio/22 para 91% em maio/23 e caiu para menos de 1% em dezembro; ao meio-dia com sol pode haver venda, e à noite há compra.
Por que importa: Mostra que o risco do desbalanço mudou de natureza ao longo do ano e entre 2022 e 2023: no verão, o erro da produção solar dirige o custo, no inverno, o do consumo. Orienta onde investir o esforço de modelagem por estação.
Como testar: Posição líquida horária da carteira inteira (soma de todos os segmentos) = consumo − produção, em kWh, por dia. Medir, para maio a agosto de 2022 e de 2023, a fração de dias com posição líquida negativa (venda) às 11h–14h e a fração de dias com posição líquida positiva (compra) às 20h–5h, e a razão entre as frações de horas de venda de maio/23 e maio/22. Posição líquida não é desbalanço: não usar previsão nem erro nesta hipótese.
Confirma se: em maio a agosto de 2023, pelo menos 60% dos dias têm posição líquida negativa (venda) em pelo menos uma das horas das 11h às 14h, pelo menos 95% dos dias têm compra às 20h–5h, e a fração de horas de venda em maio/23 é pelo menos 2 vezes a de maio/22.
Refuta se: menos de 30% dos dias de maio a agosto de 2023 têm venda líquida às 11h–14h.
Tempo estimado: 1 h | Impacto: médio
Prioridade sugerida: Descritiva, rápida; serve de base para a narrativa de negócio.
Observações: A carteira é dominada por empresas (403 GWh de 465 GWh de consumo no período): a posição líquida pode ser de compra em quase todas as horas e o critério de venda não se cumprir; isso também é resultado. Resultado intermediário (entre 30% e 60%) é inconclusivo. A fase 0 já mostra os agregados mensais; o teste novo é por hora e por dia.
