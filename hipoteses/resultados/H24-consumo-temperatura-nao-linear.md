# Resultado — H24

Hipótese: [H24](../H24-consumo-temperatura-nao-linear.md)
Script: [H24-consumo-temperatura-nao-linear.py](../scripts/H24-consumo-temperatura-nao-linear.py) (usa [comum_nivel_b.py](../scripts/comum_nivel_b.py))
Veredito: CONFIRMADA (as duas condições de confirmação se cumprem; a evidência é frágil na faixa extrema)
Critério aplicado: Confirma se o modelo em faixas reduz o MAE em pelo menos 3% e se a inclinação da faixa abaixo de −10 °C difere em pelo menos 30% da faixa de 0 a 10 °C. Refuta se a diferença relativa é menor que 15%. Duração do dia como controle nos dois modelos (alteração registrada no desenho no portão do nível A).
Tipo de teste: regressão por faixas de temperatura contra graus-dia linear, consumo residencial diário, no relógio dos dados.

Amostra: 31 unidades residenciais, 19.217 unidades-dia, 630 dias; duração do dia de 5,7 a 18,3 h. Temperatura: medida (histórico convertido para a hora local) no treino e previsão do dia D na predição. Só 148 condado-dias (23 dias distintos) abaixo de −10 °C; o mínimo do desenho (15 dias) é cumprido.

## Evidência

MAE diário (kWh por ponto e dia), treino congelado no início de cada janela:

| Janela | n | A (graus-dia, base 15 °C) | B (faixas) | Redução de B |
|---|---|---|---|---|
| 2023-02 | 866 | 3,845 | 3,942 | −2,53% (piora) |
| 2023-03 | 928 | 4,692 | 4,458 | +4,99% |
| 2023-04 | 882 | 4,043 | 2,861 | +29,25% |
| 2023-05 | 867 | 2,385 | 1,555 | +34,79% |
| Agregado | 3.543 | 3,759 | 3,224 | **+14,23%** |

Inclinações por faixa (amostra toda, modelo B, % do consumo médio da unidade por °C): abaixo de −10 °C: −7,02; de −10 a 0 °C: −5,65; de 0 a 10 °C: −4,65; acima de 10 °C: −0,12. R² de A 0,857 e de B 0,876. Efeito da duração do dia: −4,9% (A) e −5,6% (B) por hora.

- **Diferença entre a inclinação abaixo de −10 °C e a de 0 a 10 °C: 50,9%** (critério: ≥30%).
- Bootstrap por unidade (300): mediana 52,2%, p5 23,1%, p95 78,0%. O limite inferior do intervalo fica abaixo de 30% e acima de 15%.
- Ambas as condições de confirmação se cumprem; o limite de refutação (15%) não é alcançado.

Desvios do desenho:
- Nenhum no critério. Sensibilidade rodada **depois** da primeira leitura e fora do critério: A com graus-dia de base 10 °C (A10) tem MAE agregado de 3,261; B contra A10 dá +1,13% (B vence em março a maio, perde −1,86% em fevereiro), e A10 contra A dá +13,25%.

Limitações:
- O ganho agregado de 14,23% vem sobretudo de abril e maio (29% e 35%), quando o modelo linear em graus-dia com base 15 °C extrapola mal na primavera; a sensibilidade com base 10 °C mostra que cerca de 13 dos 14 pontos vêm da escolha da base, e não da forma em faixas. Contra um benchmark linear mais forte (A10), o ganho de B é de 1,1%, abaixo do limite de 3% do critério. O critério foi aplicado como escrito, contra o A definido no desenho.
- Em fevereiro, a janela mais fria, B piora 2,5%.
- A faixa extrema tem 23 dias distintos e o bootstrap por unidade não captura essa dependência entre unidades no mesmo dia; o intervalo real é mais largo.
- A inclinação de B abaixo de −10 °C (−7,0%) só é separada da faixa de 0 a 10 °C (−4,7%) por uma diferença de 2,4 pontos percentuais.

Implicação proposta: a não linearidade abaixo de 0 °C existe e vai no sentido esperado (inclinação mais forte no frio), mas o ganho de previsão sobre uma base de graus-dia bem escolhida é pequeno. Para o modelo de árvores (que já aprende não linearidades), o valor é incerto; sugiro testar a faixa extrema como atributo dentro do LightGBM antes de uma tarefa de PR.
