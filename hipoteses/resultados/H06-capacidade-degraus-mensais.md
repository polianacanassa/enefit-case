# Resultado — H06

Hipótese: [H06](../H06-capacidade-degraus-mensais.md)
Script: [H06-capacidade-degraus-mensais.py](../scripts/H06-capacidade-degraus-mensais.py)
Veredito: INCONCLUSIVA (Parte A confirmada só pela letra do critério, com amostra pequena e ruidosa; Parte B REFUTADA)
Critério aplicado:
- Parte A, confirma se o rendimento normalizado dos dias 1–2 do mês difere em mais de 3% da média dos dias vizinhos (25–31 do mês anterior e 3–7 do mês), com o mesmo sinal em pelo menos 70% dos meses testados. Refuta se a diferença média é <1% ou o sinal é inconsistente (<60% dos meses no mesmo sentido).
- Parte B (F6), confirma se pelo menos 60% do volume em kW das quedas tem contrapartida de alta (±10%, outro `product_type`, mesmo condado, `is_business` e data); refuta se <30%; entre os dois, inconclusivo.
Tipo de teste: Parte B = dados (tempo medido). Parte A = atributo/relógio: foto de capacidade de D-2 e radiação prevista (horizonte 22–45 h).

## Parte B — quedas de capacidade

| Medida | Resultado |
|---|---|
| Quedas diárias (dias consecutivos) | 767 (28.024 kW; maior −1.254 kW). Com todos os dias, a fase 0 conta 776 |
| Quedas no dia 1 do mês | 277 (19.397 kW, 69% do volume) |
| Quedas com contrapartida de alta (±10%) | 145 de 767 (18,9%) |
| **Fração do volume em kW com contrapartida** | **16,2%** (4.544 de 28.024 kW) |
| Dia 1 do mês / demais dias | 11,8% / 26,1% do volume |
| Sensibilidade ±5% / ±20% | 15,7% / 17,9% |

16,2% está abaixo de 30%: **Parte B refutada**. A maior parte do volume das quedas (cerca de 84%) não tem alta equivalente no mesmo condado e data, então é saída de contrato ou correção, não migração entre contratos. As altas somam 1.225 eventos e 104.435 kW, ou seja, o cadastro cresce bem mais do que cai.

## Parte A — dias 1–2 do mês

Dias de céu claro = nuvens totais previstas (9h–16h) abaixo de 40%, por condado. Rendimento normalizado = produção do dia ÷ capacidade (foto de D-2) ÷ radiação prevista do dia, por condado e dia, ponderado pela capacidade. Meses de março a setembro com pelo menos 3 condado-dias nos dois grupos: 7 de 10 (faltam 2022-05, 2022-06 e 2023-05 por falta de dias claros).

| Mês | Dias 1–2 (n) | Vizinhos (n) | Diferença (foto D-2) | Diferença (capacidade do próprio dia) |
|---|---|---|---|---|
| 2022-03 | 17 | 70 | +5,4% | +2,6% |
| 2022-04 | 24 | 19 | +16,0% | +12,4% |
| 2022-07 | 4 | 73 | +11,3% | +7,3% |
| 2022-08 | 4 | 60 | −11,6% | −15,0% |
| 2022-09 | 11 | 51 | +13,7% | +9,2% |
| 2023-03 | 7 | 7 | +185,2% | +176,1% |
| 2023-04 | 20 | 21 | −2,1% | −5,3% |

- Média +31,1% (mediana +11,3%); 6 de 7 meses com |diferença| >3%; 5 de 7 (71%) com sinal positivo. Pela letra do critério (>3% e ≥70% no mesmo sinal), a Parte A se confirma, por margem de um mês.
- Sem 2023-03 (7 condado-dias em cada grupo, +185%), a média cai para +5,4%, a mediana é +8,4% e só 4 de 6 meses (67%) são positivos, abaixo de 70%. O resultado depende de um mês.
- Diagnóstico fora do critério (a mesma conta com a capacidade do próprio dia D, que o modelo não teria): a diferença quase não muda (+2 a +9 p.p. menor), então a defasagem da foto de D-2 explica pouco da diferença. A diferença "foto D-2 menos capacidade de D" é positiva em 7 de 7 meses (média +4,4 p.p., mediana +3,6 p.p.), coerente com capacidade que cresce no dia 1 e uma foto atrasada, mas pequena frente ao ruído.

Desvios do desenho:
- Parte A: o desenho não define "céu claro" nem o rendimento "normalizado": usei nuvens totais previstas <40% (9h–16h) e o rendimento por condado e dia. O "segundo passo" (resíduo de um modelo base por dia do mês) não foi feito. Condado 12, sem estação no mapeamento, fica fora.
- Parte A usa a radiação prevista mais recente do horizonte 22–45 h, e meses de março a setembro de 2022 e março a maio de 2023 (setembro de 2021 não tem vizinhos anteriores).
- Parte B conta as quedas só entre dias consecutivos (767 contra as 776 da fase 0, que incluem quedas após lacunas), e emparelha cada alta com no máximo uma queda (maiores quedas primeiro).
- Primeira execução usou o corte de nuvens como porcentagem, sem filtrar nada; corrigi para fração (0–1) antes de qualquer leitura de veredito.

Limitações:
- A Parte A tem poucos dias claros nos dias 1–2 (4 a 24 condado-dias por mês) e uma razão por radiação prevista, que explode em dias de pouca radiação (março, abril). A diferença dos vizinhos mistura a sazonalidade da primavera (neve, dias que crescem) com o degrau de capacidade. Meses de 2022-05, 2022-06 e 2023-05 ficaram de fora.
- Não separa a defasagem de capacidade do erro de previsão de radiação. O teste de capacidade do próprio dia só indica uma ordem de grandeza.
- Parte B: quedas sem contrapartida podem ser migração para unidades de outro condado ou para unidades de previsão novas.

Implicação proposta: (1) a normalização do alvo pela capacidade (H10) deve considerar que a maioria das quedas é saída de contrato, sem compensação em outro produto: a série de capacidade não é contínua. (2) Corrigir a foto de D-2 nos dias 1–2 do mês (por exemplo, extrapolando a tendência) pode valer poucos pontos percentuais; avaliar no modelo base com o resíduo por dia do mês antes de decidir. (3) Levar ao portão a revisão do critério da Parte A (definição de dia claro e de rendimento normalizado, e sensibilidade a um mês). Não bloqueia as hipóteses seguintes.
