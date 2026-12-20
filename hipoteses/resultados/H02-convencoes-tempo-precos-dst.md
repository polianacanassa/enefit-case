# Resultado — H02

Hipótese: [H02](../H02-convencoes-tempo-precos-dst.md)
Script: [H02-convencoes-tempo-precos-dst.py](../scripts/H02-convencoes-tempo-precos-dst.py)
Veredito: CONFIRMADA
Critério aplicado: Confirma se a hora de 4.000 €/MWh no arquivo não corresponde a 18:00 local (por exemplo, aparece às 17:00 ou 19:00), ou se as bases têm convenções de DST diferentes (número de horas por dia diferente no mesmo dia de troca). Refuta se o pico aparece em `forecast_date` 2022-08-17 18:00 e as quatro bases tratam os dias de troca do mesmo modo.
Tipo de teste: dados (tempo medido). Marco externo: o regulador da Estônia (Konkurentsiamet) dá 18h–19h locais, como citado na hipótese; não busquei as fontes de novo.

Evidência:

1. **Pico de preço.** O único valor de 4.000 €/MWh de todo o arquivo está em `forecast_date` 2022-08-17 **17:00** (`origin_date` 2022-08-16 17:00, `data_block_id` 351). As 16h e 18h valem 750,08. O arquivo mostra 17:00 onde o regulador diz 18h–19h locais, um deslocamento de uma hora, compatível com CET/CEST (1 h atrás de EET/EEST).
2. **Horas por dia nos quatro dias de troca** (timestamps distintos):

| Dia | alvo | preços | histórico | previsão (`forecast_datetime`) |
|---|---|---|---|---|
| 2021-10-31 (outono) | 24 | 24 | 24 | 24 |
| 2022-03-27 (primavera) | 24 | **23** (falta 02h) | 24 | **23** (falta 03h) |
| 2022-10-30 (outono) | 24 | 24 | 24 | 24 |
| 2023-03-26 (primavera) | 24 | **23** (falta 02h) | 24 | **23** (falta 03h) |

   As bases não têm a mesma convenção: preços e previsão perdem uma hora na primavera, alvo e histórico têm sempre 24 timestamps. Preços faltam às 02h, previsão às 03h, o que é uma diferença de 1 h entre as duas. Nenhuma base tem 25 horas no outono, e nenhum timestamp se repete.
3. **Alvo.** O `train.csv` tem todas as linhas nos quatro dias, com 24 timestamps cada, mas o `target` é nulo (528 NaN: 126 + 134 + 136 + 132) exatamente às 03:00 desses quatro dias. Isso vale também no outono, quando a hora repetida deveria gerar duplicata e não lacuna.
4. **Perfil horário.** A correlação entre o perfil médio de preço por hora e o do consumo agregado é máxima sem deslocamento (0,930 em todo o período; 0,950 no inverno 2021–22) contra 0,889 (+1 h) e 0,775 (−1 h). O perfil de preço, sozinho, não sustenta o deslocamento; o pico de preço do dia é às 19h e o do consumo às 8h.

Desvios do desenho:
- O desenho propõe deslocar `forecast_date` em −1, 0 e +1 h e ver qual alinha o pico a 18:00. Verifiquei diretamente a hora do pico no arquivo (17:00) e, para o segundo marco, o deslocamento do perfil contra o consumo.
- Não repeti a consulta às fontes externas: usei o valor do regulador citado na hipótese (18h–19h locais).
- Para o DST, contei timestamps distintos por base e dia, sem separar origem de previsão (`origin_datetime`).

Limitações:
- O marco externo é um evento único e as fontes divergem entre 17h–18h e 18h–19h. O resultado do perfil horário (máxima correlação sem deslocamento) não corrobora o deslocamento, e é um marco mais fraco (o pico de preço do dia, 19h, e o do consumo, 8h, não coincidem).
- A hora faltante dos preços (02h) e da previsão (03h) difere por uma hora entre as bases, o que é coerente com convenções diferentes, mas o teste não prova qual é cada convenção.
- Não separei se o nulo do alvo às 03:00 vem da hora de troca em EET/EEST ou de tratamento do dado.
- O dado do histórico em 2023-05-30 tem 11 horas e a previsão em 2021-09-01 tem 21 e em 2023-06-01 tem 3, bordas do período, sem relação com o DST.

Implicação proposta: (1) tratar o `forecast_date` dos preços com a convenção a confirmar, e conferir contra a hora de publicação do leilão antes de usar o perfil horário do preço de D-1 como atributo (H07, H08); (2) alinhar as bases pelo timestamp com cuidado nos dias de troca de horário (preços e previsão têm 23 horas na primavera); (3) tratar o `target` nulo das 03:00 dos quatro dias como dado faltante conhecido (528 linhas), imputar ou excluir da avaliação; (4) levar ao portão a questão do deslocamento de 1 h do preço.
