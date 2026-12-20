# Resultado — H08

Hipótese: [H08](../H08-custo-desbalanco-ponderado.md)
Script: [H08-custo-desbalanco-ponderado.py](../scripts/H08-custo-desbalanco-ponderado.py) (usa [comum_nivel_b.py](../scripts/comum_nivel_b.py))
Veredito: REFUTADA (pela letra do critério, na janela fev–mai/2023; a janela de teste é de preço calmo)
Critério aplicado: Confirma se o preço médio dos 10% de horas mais caras é pelo menos 3 vezes a mediana, e os 10% de horas mais caras respondem por pelo menos 30% do custo proxy, ou a ordem dos modelos candidatos por custo proxy difere da ordem por MAE. Refuta se os 10% de horas mais caras respondem por menos de 20% do custo proxy e a ordem dos modelos é a mesma pelos dois critérios.
Tipo de teste: modelo, no relógio dos dados (treino congelado no início de cada janela, alvos até D-2, clima previsto de D-1). O preço da hora do dia D entra só na avaliação, nunca como atributo.

Desenho executado (fixado antes de ver resultados): três candidatos nas janelas de fev a mai de 2023: **A** modelo único, **B** dois modelos (consumo e produção) e **N** linha de base (valor de 168 h antes), todos na mesma amostra (375.180 linhas, 2.855 horas). Custo proxy = |erro| (kWh) / 1000 × preço (€/MWh) da hora, alinhado à hora local com +1 h (decisão H27), em duas versões: soma por unidade e erro líquido da carteira por hora (consumo menos produção).

## Evidência

Estrutura do preço (preço médio dos 10% de horas mais caras ÷ mediana):

| Período | Mediana (€/MWh) | Média do top 10% | Razão |
|---|---|---|---|
| Série inteira (set/2021 a mai/2023) | 128,3 | 431,4 | **3,36** |
| Ago a nov/2022 (crise) | 208,8 | 582,0 | 2,79 |
| Fev a mai/2023 (janelas de teste) | 84,3 | 164,6 | 1,95 |

Candidatos em fev a mai de 2023:

| Modelo | MAE (kWh) | Custo por unidade (€) | Custo da carteira (€) | % do custo nos 10% de horas mais caras (unidade / carteira) |
|---|---|---|---|---|
| B (separados) | 57,86 | 1.689.849 | 961.286 | 17,2% / 15,7% |
| A (único) | 59,79 | 1.752.267 | 1.004.898 | 17,2% / 15,7% |
| N (lag 168 h) | 87,90 | 2.554.863 | 2.004.656 | 15,6% / 14,6% |

- **Concentração do custo:** os 10% de horas mais caras respondem por 15,7% a 17,2% do custo proxy dos modelos A e B (14,6% a 15,6% da base N), **abaixo de 20%**. Como 10% das horas dariam 10% do custo se o preço fosse constante, o preço alto concentra pouco.
- **Ordem dos modelos:** B, A, N pelo MAE, pelo custo por unidade, pelo custo da carteira e pelo MAE da carteira (a mesma nos quatro). Por janela, a ordem muda uma vez: em abril, A fica à frente de B pelo custo da carteira, e B à frente pelo MAE.
- **Razão de preços:** só a série inteira passa de 3 (3,36); na janela em que o custo foi medido a razão é 1,95. O critério pede as duas condições juntas (razão e fração do custo) e a segunda não se cumpre.
- Condição de refutação: fração do custo abaixo de 20% e mesma ordem nos dois critérios. Ambas se cumprem; a de confirmação por ordem diferente não.

Desvios do desenho:
- Preços de desbalanço da Elering: não consultados (sem acesso nesta execução). Só o proxy do preço do dia seguinte.
- Só três candidatos, definidos por mim antes de ver os resultados (o desenho pede dois ou mais, sem nomeá-los). N é uma linha de base, e não um modelo de produção.
- As janelas de teste são as de fev a mai de 2023, as mesmas dos demais testes de nível B. Não há janela dentro de 2022.

Limitações:
- A janela em que o custo foi medido tem preço calmo (razão 1,95 contra 3,36 na série inteira e 2,79 na crise). A concentração do custo nas horas caras em 2022, com a crise, não foi medida, e o veredito não vale para ela. A refutação vale para a primavera de 2023.
- Os candidatos A e B têm MAE parecido (3,2% de diferença); uma ordem igual é esperada, e a mudança de abril mostra que a ordem entre eles é frágil. O custo proxy não separa A de B de forma nítida.
- O custo real depende do preço de desbalanço e do sentido do desbalanço do sistema, que não estão nos dados. O preço do dia seguinte é só uma aproximação.
- A hora de 4.000 €/MWh (17/08/2022) fica fora das janelas; o resultado não mostra o efeito dela.

Implicação proposta: manter o MAE como critério de seleção entre modelos na janela de 2023, sem ponderar a validação por preço. A H23 (pesos por preço no treino) só rodaria com H08 confirmada e fica fora do escopo. Se o critério de negócio for revisitado, medir o custo proxy também em janelas de 2022 (crise), com um desenho próprio a aprovar no portão.
