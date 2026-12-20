# Resultado — H16

Hipótese: [H16](../H16-consumo-liquido-autoconsumo.md)
Script: [H16-consumo-liquido-autoconsumo.py](../scripts/H16-consumo-liquido-autoconsumo.py)
Veredito: REFUTADA (pela cláusula do gradiente com a capacidade; o efeito de dia claro existe e é grande)
Critério aplicado: Confirma se o consumo por ponto das 10h às 15h é ≥5% menor em dias claros que em nublados (mesma temperatura ±2 °C, mesmo tipo de dia, mesma unidade) e o efeito no grupo de maior capacidade por ponto é ≥2 vezes o do grupo de menor capacidade. Refuta se a diferença é <2% ou de sinal oposto, ou se o efeito do grupo de maior capacidade é <1,3 vez o do outro.
Tipo de teste: passo EXPLICATIVO, com radiação medida de D (só para entender o mecanismo, como no desenho). Não respeita o relógio de previsão e não é atributo.

Evidência (efeito = consumo por ponto em dias claros ÷ em nublados − 1; média ponderada pelo consumo médio da unidade; abril–setembro, 10h–15h; 67 unidades, 15 condados):

| Grupo | n | Efeito geral | Maior capacidade/ponto | Menor capacidade/ponto | Razão alto/baixo | Unidades com efeito <0 |
|---|---|---|---|---|---|---|
| todas | 67 | −39,6% | −39,9% | −33,1% | **1,20** | 96% |
| residenciais | 31 | −56,0% | −60,5% | −52,4% | **1,15** | 100% |
| empresas | 36 | −39,3% | −47,3% | −19,4% | **2,44** | 92% |

- **Parte 1 (efeito ≥5%): passa com folga.** A queda é de 40% a 56%, e 96% das unidades têm sinal negativo.
- **Parte 2 (gradiente): falha nas residenciais e em todas as unidades juntas.** A razão é 1,20 e 1,15, abaixo de 1,3, e é isso que dispara a cláusula de refutação. Só as empresas passam (2,44, acima de 2), e o desenho as separa justamente por poder ter outra causa (ar-condicionado).
- A correlação de Spearman entre o efeito e a capacidade por ponto é fraca e de sinal diferente conforme o grupo: +0,16 (todas), −0,35 (residenciais) e −0,32 (empresas). Efeito mais negativo com mais capacidade, como esperado pelo mecanismo, só aparece nos dois últimos.
- Amostra: 8.808 unidade-dias (6.496 úteis, 1.959 de fim de semana, 353 feriados). Feriados têm só 40 unidade-dias nublados.

Sensibilidades (fora do desenho; não alteram o veredito):
- Acrescentar o mês como controle (mesma unidade, tipo de dia, faixa de temperatura e mês): residenciais −61,6%, razão 1,12; todas −41,4%, razão 0,89; empresas −41,1%, razão 1,15. O efeito não vem de tendência ou sazonalidade.
- Placebo, consumo das 0h–4h com a classe de radiação do mesmo dia: residenciais −7,9%, empresas +0,3%. Placebo das 20h–23h: residenciais −9,8%, empresas −0,8%. O efeito forte é próprio das horas de sol, o que é coerente com autoconsumo (medidor líquido) e não com um confundidor geral. Os −8% a −10% residenciais fora do sol indicam um confundidor menor.

Desvios do desenho:
- Controle de temperatura ±2 °C feito por faixas de 4 °C, com duas posições (0 e 2 °C) e média dos dois resultados, em vez de pareamento exato. Dia útil, fim de semana e feriado definidos com uma lista fixa de feriados da Estônia entre abril e setembro de 2022–2023 (escrita no script), sem biblioteca externa.
- Radiação e temperatura por condado (média das estações mapeadas), das 10h às 15h do dia; condado 12 sem estação fica fora. Dia claro = quartil superior e nublado = quartil inferior da radiação, por condado. Células com menos de 3 dias em cada grupo são descartadas.
- Capacidade por ponto = `installed_capacity` ÷ `eic_count` (foto de D-2), médio por unidade; os dois grupos são cortados na mediana (todas: 18,5; residenciais: 11,7; empresas: 36,6 kW por ponto).
- O desenho não diz como agregar entre unidades; usei média ponderada pelo consumo médio por ponto da unidade e informei também a mediana.

Limitações:
- O corte na mediana de capacidade por ponto e só 31 unidades residenciais (15 e 16 por grupo) tornam a razão alto/baixo instável: a razão pela mediana das residenciais é 1,11 e das todas é 0,71, ou seja, o resultado do gradiente depende da agregação.
- A capacidade por ponto não é a razão entre capacidade e carga de cada casa, então o gradiente pode ser diluído; o teste não mede o autoconsumo direto.
- O efeito residencial fora do sol (−8% a −10%) mostra que dias claros diferem em algo além do autoconsumo.
- O critério foi escrito para uma única população; o resultado muda conforme se pool-ou separa `is_business` (empresas passam no gradiente). Este registro não altera o critério.

Implicação proposta: o efeito de radiação sobre o consumo de 10h às 15h é real e grande, então a radiação prevista é candidata a atributo do modelo de consumo (passo preditivo, só com radiação prevista) e o erro de produção e de consumo tende a andar junto em dias nublados. A hipótese de gradiente com capacidade não se sustenta com esta amostra, então não usar capacidade por ponto como modulador do efeito sem novo teste. A leitura de H07, H09 e H11 deve considerar que o consumo é líquido nas horas de sol. Levar ao portão: refazer o gradiente com mais unidades ou com capacidade por unidade e vizinhança, e decidir sobre H22.
