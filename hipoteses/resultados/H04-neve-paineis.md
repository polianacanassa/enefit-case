# Resultado — H04

Hipótese: [H04](../H04-neve-paineis.md)
Script: [H04-neve-paineis.py](../scripts/H04-neve-paineis.py) (usa [comum_nivel_b.py](../scripts/comum_nivel_b.py))
Veredito: CONFIRMADA (a segunda parte, o ganho de MAE, fica perto do limite: 5,39% contra 5%)
Critério aplicado: Confirma se, no mesmo decil de radiação prevista, a proporção de dias com produção zero é pelo menos 3 vezes maior com neve acumulada do que sem, e o atributo reduz o MAE de produção de dezembro a fevereiro em pelo menos 5%. Refuta se a razão de proporções fica abaixo de 1,5 ou o ganho de MAE no inverno fica abaixo de 1%.
Tipo de teste: Parte 1 de dados/física (neve observada até D-1 10h e prevista para D). Parte 2 de modelo/atributo no relógio dos dados. Decisões do portão aplicadas: histórico convertido de UTC+3 fixo para a hora local; radiação prevista truncada em zero; modelo em nível com capacidade como atributo.

Definições fixadas antes de rodar:
- **Neve acumulada de D** (por condado) = neve observada (`snowfall` do histórico, em cm) desde o dia seguinte ao último dia com temperatura máxima acima de 0 °C nos 7 dias anteriores (ou desde D-7 se não houve degelo) até D-1 10h, mais a neve prevista para D (`snowfall` da previsão em m de água equivalente × 1000 = cm de neve, razão 10:1). A temperatura máxima de D-1 usa só as horas até 10h.
- **"Com neve acumulada"** = pelo menos 1,0 cm. Só a distribuição da neve acumulada foi inspecionada para fixar esse limiar (mediana 0,94 cm; 49% dos condado-dias de nov–mar passam de 1,0 cm); sensibilidades em 0,2 e 3,0 cm.
- **Produção zero ao meio-dia** = produção máxima entre 10h e 14h igual a zero (unidade×dia, nov–mar); decis da radiação prevista de D (soma diária de `surface_solar_radiation_downwards`) por condado e dia.

## Parte 1 — dias com produção zero ao meio-dia

19.771 unidades-dia de novembro a março, 1.124 com produção zero ao meio-dia (5,7%); 965 (9,7% dos dias com neve) contra 159 (1,6% dos dias sem neve). Razão de proporções poolada por Mantel-Haenszel nos decis da radiação prevista: **3,97**.

| Decil de radiação prevista | n com neve | n sem neve | Zeros com neve | Zeros sem neve | Razão |
|---|---|---|---|---|---|
| 1 (mais escuro) | 1.197 | 783 | 13,0% | 4,3% | 3,00 |
| 2 | 1.305 | 670 | 14,0% | 4,0% | 3,48 |
| 3 | 1.429 | 550 | 15,0% | 3,3% | 4,58 |
| 4 | 1.295 | 681 | 12,1% | 2,3% | 5,16 |
| 5 | 1.143 | 834 | 9,0% | 3,1% | 2,89 |
| 6 | 962 | 1.014 | 7,3% | 1,3% | 5,68 |
| 7 | 685 | 1.293 | 6,1% | 1,2% | 4,96 |
| 8 | 891 | 1.090 | 3,5% | 0,7% | 4,74 |
| 9 | 604 | 1.368 | 1,0% | 0,1% | 13,59 |
| 10 (mais claro) | 414 | 1.563 | 0,7% | 0,0% | indefinida (nenhum zero sem neve) |

- A razão poolada (3,97) passa de 3, e 8 dos 9 decis com razão definida passam de 3 (o decil 5 fica em 2,89). Nos 9 decis a razão passa de 1,5, longe do limite de refutação.
- Sensibilidade ao limiar: ≥0,2 cm, razão 5,24; ≥3,0 cm, razão 3,35. Nos três limiares a razão passa de 3.
- **Neve regional ou falha isolada:** os 1.124 zeros ocorrem em 195 dias; em 122 deles há zeros em pelo menos 3 condados, e em 6 dias pelo menos 25% das unidades têm zero. Não são só unidades isoladas. As unidades 3, 49 e 17, citadas na hipótese, somam 371 dos 1.124 zeros (33%); sem elas a razão sobe para 5,83, então o resultado não depende delas.

## Parte 2 — atributo de neve acumulada no modelo de produção

LightGBM em nível (300 árvores, 3 sementes, mesmos hiperparâmetros), treino congelado no início de cada janela, inverno 2022–23:

| Janela | MAE sem o atributo | MAE com o atributo | Ganho |
|---|---|---|---|
| 2022-12 | 2,281 | 2,176 | +4,60% |
| 2023-01 | 3,939 | 3,926 | +0,31% |
| 2023-02 | 14,278 | 13,266 | +7,09% |
| **Agregado dez–fev** | **6,577** | **6,222** | **+5,39%** |

O ganho agregado (5,39%) passa de 5% e do limite de refutação (1%). Ele depende bastante de fevereiro, que tem a maior produção e portanto mais peso no MAE em kWh; janeiro quase não muda.

Desvios do desenho:
- Neve prevista convertida de m de água equivalente para cm de neve com razão 10:1 (as unidades da previsão e do histórico são diferentes); a razão é uma suposição (máximo horário previsto 3,27 cm contra 2,66 cm observado, ordens de grandeza compatíveis).
- N = 7 dias e limiar de 1,0 cm fixados antes do teste, como pede o desenho ("N fixado antes"); o limiar não vem do desenho.
- O desenho pede "inverno 2022–23" para o modelo; usei dezembro, janeiro e fevereiro (março fica fora). Treino congelado no início de cada janela.
- Condado 12 (sem estação) usa a média nacional de temperatura e de neve observada.

Limitações:
- O ganho de MAE de 5,39% está a 0,39 ponto do limite de 5% e dentro da faixa de ruído de modelo (as sementes de uma janela variam de 1% a 2%); com 3 janelas e uma delas sem ganho, a confirmação desse critério é frágil.
- O teste da Parte 1 mostra associação, controlada pela radiação prevista, entre neve acumulada e zero ao meio-dia; não prova o mecanismo (neve sobre o painel) contra, por exemplo, falha de comunicação em dias de tempestade. Mas zeros em vários condados no mesmo dia e a razão estável sem as unidades 3, 49 e 17 reduzem a hipótese de falha isolada.
- A razão do decil mais claro não é calculável (nenhum zero sem neve).
- A neve acumulada usa temperatura e neve do histórico em hora local (decisão do portão) e a previsão para D; o teste não separa quanto vem de cada parte.

Sequência: a H04 foi confirmada, o que libera a H17 (F9) pelo critério da própria hipótese; ela não faz parte desta rodada e não foi executada.

Implicação proposta: criar o atributo de neve acumulada (observado até D-1 10h desde o último degelo, mais neve prevista para D) e incluí-lo no modelo de produção de inverno; reavaliar o ganho com mais invernos antes de depender dele. Tarefa de PR, se aprovado.
