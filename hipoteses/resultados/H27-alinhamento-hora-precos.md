# Resultado — H27

Hipótese: [H27](../H27-alinhamento-hora-precos.md)
Script: [H27-alinhamento-hora-precos.py](../scripts/H27-alinhamento-hora-precos.py)
Veredito: CONFIRMADA
Critério aplicado: Confirma se, nos dois dias de primavera, a hora faltante dos preços é 02h e a da previsão é 03h, e s = +1 é o único deslocamento em que as horas ausentes dos preços coincidem com as da previsão (2 de 2). Refuta se a hora faltante dos preços é 03h nos dois dias e s = 0 é o único deslocamento que as faz coincidir.
Tipo de teste: dados, estrutura de calendário (tempo medido), sem modelo nem correlação.

Evidência:

1. **Hora faltante na primavera** (dias 2022-03-27 e 2023-03-26, iguais nos dois):

| Base | Hora faltante |
|---|---|
| preços (`forecast_date`) | **02h** |
| previsão (`forecast_datetime`) | **03h** |
| alvo (`target` nulo; os timestamps existem) | **03h** |
| histórico | nenhuma (24 horas) |

2. **Horas ausentes em todo o período contra a grade horária completa:** preços 2 (02h dos dois dias de primavera), previsão 2 (03h dos mesmos dias), histórico 0, timestamps do alvo 0. Não há nenhuma outra hora ausente em nenhuma base.

3. **Coincidência com as horas ausentes da previsão, por deslocamento do preço:**

| s | Horas ausentes dos preços após o deslocamento | Coincidem com a previsão | Dentro do conjunto de alvo nulo |
|---|---|---|---|
| −1 | 01h | 0 de 2 | 0 de 2 |
| 0 | 02h | 0 de 2 | 0 de 2 |
| **+1** | **03h** | **2 de 2** | **2 de 2** |

   Somar 1 h ao `forecast_date` é o único deslocamento que leva a lacuna dos preços para a mesma hora da lacuna da previsão e do alvo.

4. **Outono (descritivo, sem peso no veredito):**
   - Previsão: a hora das 03h aparece duas vezes (448 linhas contra 224 nas outras horas) em 31/10/2021 e 30/10/2022. A hora repetida está preservada, com timestamp duplicado.
   - Alvo: a hora das 03h tem `target` nulo nos dois dias (126 e 136 linhas), sem duplicata de timestamp.
   - Preços: 24 timestamps distintos, sem duplicata de `forecast_date` nem de `origin_date`, e o bloco do dia tem 24 linhas (23 na primavera). A hora repetida do relógio CET (02h) aparece uma só vez; não dá para saber qual das duas foi mantida.
   - Histórico: 24 timestamps nos dois dias, sem lacuna na primavera nem duplicata no outono.

Desvios do desenho: nenhum.

Limitações:
- O teste mostra qual relógio gerou a série de preços (CET/CEST) e o deslocamento constante que a alinha ao alvo (+1 h, o ano todo, porque as duas zonas trocam de horário no mesmo instante UTC). Não mostra se há erro de rótulo dentro do relógio.
- Depende de a previsão e o alvo estarem em hora local da Estônia. A previsão tem a lacuna das 03h e a repetição das 03h, e o alvo tem a hora das 03h nula nos quatro dias; os dois são coerentes com isso, mas é uma leitura do calendário e não uma documentação.
- No outono, a hora repetida dos preços foi colapsada de um jeito que o arquivo não registra. O valor dos preços às 02h–03h do dia de troca de outono é ambíguo, e esse par de horas deve ser tratado como a própria troca.
- Sem o marco 3 da H02 (perfil contra o consumo, que favoreceu s = 0): esse perfil é uma correlação agregada e não identifica o relógio; este teste é estrutural e tem prioridade sobre ele.

Observação sobre a H01 (fora do critério): o histórico de clima não tem lacuna na primavera nem duplicata no outono, ou seja, não tem estrutura de horário de verão. Isso é coerente com um relógio de fuso fixo, como a decisão 1 supõe, mas não identifica o valor do deslocamento (UTC+3); o +1 h vem do teste da H01.

Implicação proposta: no tratamento de preços, somar 1 h ao `forecast_date` (convertendo de CET/CEST para a hora local da Estônia), e depois descartar as horas de troca como a própria troca. É tarefa de PR e não foi aplicada.
