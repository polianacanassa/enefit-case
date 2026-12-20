# Resultado — H14

Hipótese: [H14](../H14-unidade-do-alvo.md)
Script: [H14-unidade-do-alvo.py](../scripts/H14-unidade-do-alvo.py)
Veredito: CONFIRMADA
Critério aplicado: Confirma se o máximo horário de produção por kW fica entre 0,6 e 1,0 em dias claros de verão, a soma diária por kW fica entre 3 e 7 em dias claros de junho–julho, e o consumo anual por ponto residencial fica entre 1.500 e 20.000. Refuta se qualquer medida ficar uma ordem de grandeza fora da faixa.
Tipo de teste: física (tempo medido). Capacidade = foto de `client.csv` de D-2.

Evidência:

| Medida | Resultado | Faixa | Dentro? |
|---|---|---|---|
| (1) máx. horário por kW, mediana das 67 unidades | 0,655 (p5 0,453; p95 0,792; máx. 0,884) | 0,6–1,0 | sim (75% das unidades dentro) |
| (2) soma diária por kW, mediana de 400 unidades-dia | 5,00 (p5 2,09; p95 6,36; máx. 7,64) | 3–7 | sim (mediana por unidade: 1,39–6,95; 93% das unidades na faixa) |
| (3) consumo anual por ponto, 31 unidades residenciais | mediana 8.468 kWh (5.277–10.945) | 1.500–20.000 | sim (100%) |

Nenhuma medida chega perto de uma ordem de grandeza de distância: o máximo horário por kW é 0,88, muito longe de 10 (Wh) e de 0,06 (MWh).

Desvios do desenho:
- O desenho não define "dia de céu claro". Usei cobertura de nuvens total média das 8h às 16h, em todas as estações do `historical_weather`, abaixo de 15%. Isso deu só 6 dias (07/06, 24–26/06, 21–22/07/2022). Só 2022 entra, porque o verão de 2021 não está nos dados.
- O consumo anual usa 01/09/2021–31/08/2022. Algumas unidades têm menos de 365 dias (mínimo 219), o que subestima o total anual delas.

Limitações:
- Confirmar kWh só exclui Wh e MWh. Não prova a unidade (observação da própria H14).
- Seis dias claros são poucos. Uma parte das unidades fica abaixo de 0,6 no máximo horário (25%), provavelmente por sombreamento, orientação ou capacidade defasada (ver H06).
- O consumo por ponto usa a média de `eic_count` do período e não identifica o cliente (ver H25).

Implicação proposta: tratar o alvo como kWh na conversão do erro em euros (kWh ÷ 1.000 × €/MWh). H08 e os relatórios de custo podem prosseguir.
