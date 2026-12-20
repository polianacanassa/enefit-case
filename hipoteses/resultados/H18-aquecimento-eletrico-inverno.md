# Resultado — H18

Hipótese: [H18](../H18-aquecimento-eletrico-inverno.md)
Script: [H18-aquecimento-eletrico-inverno.py](../scripts/H18-aquecimento-eletrico-inverno.py)
Veredito: CONFIRMADA (com R² no limite: 0,51 nos dias úteis e 0,50 com todos os tipos de dia; fim de semana e feriado ficam abaixo de 0,5)
Critério aplicado: Confirma se, em novembro a março, o R² é pelo menos 0,5, a inclinação é negativa e vale pelo menos 3% do consumo médio de inverno por °C, e a inclinação em junho a agosto é menos de um terço da de inverno. Refuta se o R² em novembro a março é menor que 0,2 ou a inclinação vale menos de 1% do consumo médio por °C.
Tipo de teste: passo EXPLICATIVO, com temperatura medida de D (histórico, média diária do condado). Não respeita o relógio de previsão e não é atributo. O passo preditivo (temperatura de `forecast_weather.csv`) não foi rodado.

Evidência (31 unidades residenciais, 14 condados; consumo diário por ponto de medição ÷ média de inverno da unidade, de modo que a inclinação já é fração do consumo médio de inverno por °C; 300 dias de inverno de nov/2021–mar/2022 e nov/2022–mar/2023; temperatura diária média −1,2 °C, de −20,7 a 12,4):

| Estação | Tipo de dia | n | Inclinação (% do consumo médio de inverno por °C) | R² |
|---|---|---|---|---|
| inverno (nov–mar) | útil | 6.561 | **−4,14%** | **0,512** |
| inverno | fim de semana | 2.332 | −4,08% | 0,481 |
| inverno | feriado | 306 | −4,55% | 0,439 |
| inverno | todos | 9.199 | −4,23% | 0,504 |
| verão (jun–ago) | útil | 1.938 | −0,39% | 0,074 |
| verão | fim de semana | 788 | −0,43% | 0,072 |
| verão | todos | 2.788 | −0,39% | 0,066 |

- **Inclinação:** negativa em todos os tipos de dia, entre 4,1% e 4,6% do consumo médio de inverno por °C (−1,60 kWh por ponto por °C nos dias úteis), acima do mínimo de 3% e muito acima do limite de refutação (1%).
- **Verão como controle:** a razão |inclinação de verão| ÷ |inclinação de inverno| nos dias úteis é 0,09, abaixo de um terço (0,33). Em verão o R² é 0,07.
- **R²:** dias úteis 0,512 e todos os dias 0,504 (≥0,5); fim de semana 0,481 e feriado 0,439 (<0,5, mas muito acima do limite de refutação de 0,2).
- **Robustez:** por unidade (dias úteis), R² mediana 0,61 (p25 0,51; p75 0,64), inclinação mediana −4,3% por °C e inclinação negativa em 100% das 31 unidades. Por inverno: 2021–22, −4,44% e R² 0,49; 2022–23, −3,74% e R² 0,56. Série diária da carteira (média das unidades, dias úteis, n=214): −4,39% e R² 0,66.
- **Razão inverno/verão do consumo por ponto:** 3,6 (36,9 contra 10,2 kWh/dia), abaixo dos "4 a 5" da fase 0.
- **Forma:** o consumo (fração da média de inverno) sobe de 0,65 (>5 °C) para 0,87, 0,99, 1,23, 1,43 e 1,76 (<−15 °C), com degraus de 0,12 a 0,24 por faixa de 5 °C, sem sinal claro de saturação até −15 °C (46 unidade-dias abaixo disso).

Desvios do desenho:
- O desenho pede "regredir o consumo diário por ponto" sem dizer como juntar as unidades; usei a regressão poolada com o consumo de cada unidade dividido pela sua média de inverno (nov–mar), e a regressão por unidade como robustez. O R² poolado de 0,51 inclui variação entre condados, estações e unidades e não é o de uma série única.
- Tipo de dia com lista fixa de feriados da Estônia (24–26/12, 1/1, 24/2, 23–24/6) escrita no script. "Separando por tipo de dia" foi lido como três regressões (útil, fim de semana, feriado), mais a de todos os dias.
- A temperatura é a média diária do condado a partir das estações mapeadas; condado 12 (sem estação no mapeamento) fica fora. Dias com menos de 24 horas de clima ou de consumo foram descartados.
- A sequência da hipótese (rodar primeiro; H24 só roda se esta confirmar) foi respeitada: H24 não foi executada.

Limitações:
- O R² fica no limite do critério: 0,512 nos dias úteis e 0,504 com todos os dias, e cai a 0,48 e 0,44 em fim de semana e feriado. Se o critério exigir R² ≥0,5 em cada tipo de dia, o resultado seria inconclusivo; a leitura adotada aqui é a de dias úteis e de todos os dias.
- O teste não separa aquecimento elétrico de iluminação em dias curtos (a temperatura e a duração do dia andam juntas ao longo do inverno), nem bomba de calor de aquecedor resistivo (observação da hipótese). A diferença entre as duas estações pode refletir também a duração do dia.
- O consumo é líquido da geração própria (H16): em dias frios e curtos há menos geração, o que também eleva o consumo medido.
- Só 31 unidades residenciais, em dois invernos.
- O passo preditivo (previsão de temperatura) e a não linearidade (H24) não foram testados.

Implicação proposta: a temperatura de D, vinda da previsão de `forecast_weather.csv`, deve entrar como atributo central do modelo de consumo residencial. A hipótese autoriza a H24 (forma não linear da relação) pelo critério de sequência, mas isso fica para o portão. Ao decidir, ponderar que o R² está no limite do critério e que a duração do dia é um confundidor que a temperatura não separa.
