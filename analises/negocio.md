# Análises de negócio

Perguntas que a liderança de negócio faz além de "quanto vamos consumir amanhã?". Cada seção traz **um número forte**, **uma figura** e a **fonte** (hipótese ou script). Os dados vão de setembro de 2021 a maio de 2023 (o histórico de consumo e produção termina em 31/05/2023).

**Como ler.** Um *prosumidor* é um cliente que consome energia e também produz, quase sempre com painéis solares. A *posição líquida* é consumo menos produção: acima de zero a Enefit compra energia; abaixo de zero ela vende. O *MAE* é o erro médio da previsão, em kWh. Valores em kWh, MWh (mil kWh) ou kW são de energia ou potência da carteira, somando todas as unidades.

**Como reproduzir.** As figuras e os números calculados saem de `analises/gerar_analises.py`, que lê `data/extraido/` (não vai para o Git) e grava `analises/figuras/*.png` e `analises/numeros_calculados.json`. Os números de hipóteses que sustentam as manchetes e as figuras estão em `analises/numeros_das_hipoteses.py`, e um teste (`tests/test_analises_numeros.py`) confere cada um contra o arquivo de resultado citado e contra a forma em que aparece neste texto. Os demais números do texto (por exemplo as razões de 1,3 e 1,6 vez da H20) são citados à mão a partir do arquivo de resultado da hipótese indicada na seção e não passam por esse teste.

```bash
python -I analises/gerar_analises.py data/extraido analises
```

---

## a. Produção solar e risco

**Número forte: a produção solar da carteira passou de 42% do consumo em maio de 2022 para 91% em maio de 2023.**

![Produção sobre consumo e perfil de compra e venda](figuras/a_producao_e_risco.png)

- Em maio de 2023 a carteira **vende energia ao meio-dia** (em média 43 MWh por hora entre 11h e 14h; em maio de 2022 eram 7 MWh) e **compra à noite** (em média 29 MWh por hora entre 20h e 5h). Em 97% dos dias de maio de 2023 houve venda em ao menos uma hora entre 11h e 14h, e em 100% dos dias houve compra em todas as horas entre 20h e 5h.
- A produção varia muito com a estação: em dezembro de 2022 ela cobriu menos de 1% do consumo (0,4%). A produção quase some no inverno e chega perto de cobrir o consumo no fim da primavera. Isso muda o tamanho do que precisa ser previsto, mas qual dos dois erros, produção ou consumo, pesa mais em cada estação **não foi medido** aqui (a H20 trata só da posição de compra e venda, e não do erro de previsão).
- **Ressalva:** os dados terminam em maio, então não sabemos o que aconteceu em junho a agosto de 2023. A hipótese H20 pedia que a fração de horas de venda em maio de 2023 fosse ao menos o dobro da de maio de 2022; ela ficou em 1,3 vez (1,6 vez contando as 24 horas), porque a carteira já vendia em três quartos das horas de meio-dia em 2022. Por isso a H20 foi **inconclusiva**: o que vale é o retrato de maio de 2023, e não um "dobrou".

**Fonte:** razão e perfil horário calculados em `analises/gerar_analises.py` (`razao_producao_consumo_mensal` e `perfil_horario_posicao_liquida`, `analises/calculos.py`); dias de venda e compra em [H20](../hipoteses/resultados/H20-posicao-liquida-sazonal.md). Os 42% e 91% conferem com a fase 0 (`docs/fase-0/fase-0.md`).

---

## b. Efeito do tempo

**Número forte: no inverno, cada grau a menos de temperatura vem junto de um consumo cerca de 4% maior nas casas.**

![Consumo por faixa de temperatura e neve na produção](figuras/b_efeito_do_tempo.png)

- **Temperatura e consumo (casas, inverno):** o consumo residencial diário é maior em 4,1% do consumo médio de inverno a cada grau a menos (dias úteis, de novembro a março; é uma associação medida, e não uma prova de causa). A relação explica pouco mais da metade da variação (R² de 0,51, no limite do critério de 0,5) e a duração do dia anda junto com a temperatura, então o teste não separa os dois efeitos ([H18](../hipoteses/resultados/H18-aquecimento-eletrico-inverno.md)).
- **O frio forte pesa mais por grau:** abaixo de −10 °C cada grau a menos vem junto de um consumo 7,0% maior, contra 4,7% entre 0 e 10 °C, uma diferença relativa de 51% ([H24](../hipoteses/resultados/H24-consumo-temperatura-nao-linear.md)). A faixa extrema tem só 23 dias distintos na amostra, então essa diferença é incerta.
- **Neve e produção:** em dias de inverno com neve acumulada, 9,7% dos dias tiveram produção zero ao meio-dia, contra 1,6% sem neve. Com a mesma luz prevista, a chance de produção zero é cerca de 4 vezes maior (razão 3,97; é uma associação, e a neve acumulada pode andar junto com outras condições de inverno) ([H04](../hipoteses/resultados/H04-neve-paineis.md)).

**Fonte:** [H18](../hipoteses/resultados/H18-aquecimento-eletrico-inverno.md), [H24](../hipoteses/resultados/H24-consumo-temperatura-nao-linear.md) e [H04](../hipoteses/resultados/H04-neve-paineis.md). O gráfico usa os números desses arquivos.

---

## c. Consumo descontado do autoconsumo

**Número forte: nas horas de sol de dias claros, o consumo medido nas residências cai 56% em relação aos dias nublados.**

![Consumo medido em dias claros contra nublados](figuras/c_consumo_liquido.png)

- O consumo que a Enefit mede já vem **líquido do que o cliente produz e usa na hora**. Quando o sol aparece, o consumo medido cai (casas −56%, empresas −39%, nas horas das 10h às 15h, com mesma temperatura e mesmo tipo de dia). Em dias nublados acontece o contrário: a produção cai e o consumo medido sobe, e os dois erros de previsão tendem a andar na mesma direção.
- **Ressalva:** a queda fora do horário de sol também existe nas casas (−8% a −10%), então dia claro difere em algo além do autoconsumo. A hipótese de que o efeito seria maior em casas com mais capacidade por ponto **não** se confirmou (razão de 1,15, abaixo do mínimo de 1,3).

**Fonte:** [H16](../hipoteses/resultados/H16-consumo-liquido-autoconsumo.md), explicação com radiação medida do dia (não é uma previsão).

---

## d. Empresas contra residências

**Número forte: o consumo por ponto de medição das empresas caiu 15% de janeiro de 2022 para janeiro de 2023; o das casas oscila 4,2 vezes entre inverno e verão.**

![Consumo por ponto de medição: casas e empresas](figuras/d_empresas_e_residencias.png)

- **Casas:** em janeiro de 2022 cada ponto consumia 45,2 kWh por dia; em julho, 10,8 kWh (4,2 vezes menos). Em dezembro de 2022 o valor foi de 46,9 kWh. A diferença entre inverno e verão tem mais de uma origem possível (frio, dias curtos e, nas horas de sol, o consumo de verão já vem descontado do que a casa produz e usa na hora, ver c), então a razão de 4,2 vezes não mede sozinha o efeito do frio (ver b).
- **Empresas:** cada ponto consumia 612 kWh por dia em janeiro de 2022 e 520 kWh em janeiro de 2023 (−15,0%). As casas, no mesmo intervalo, variaram −4,0%. As empresas também têm sazonalidade (345 kWh por ponto em julho de 2022, contra 612 em janeiro), mas menos marcada.
- **Não sabemos por que as empresas caíram.** A fase 0 levantou duas explicações (crise de energia ou entrada de clientes menores, que baixam a média por ponto), e nenhuma foi testada ainda (hipótese 13 da fase 0, "a definir"). Não afirme uma causa.

**Fonte:** calculado em `analises/gerar_analises.py` (`consumo_por_ponto_mensal`, `analises/calculos.py`): soma do consumo do mês dividida pela soma dos pontos de medição do `client.csv` de D-2. O resultado de 4 a 5 vezes bate com a fase 0; o valor de 3,6 vezes da [H18](../hipoteses/resultados/H18-aquecimento-eletrico-inverno.md) é outra conta (normalizada por unidade, inverno de novembro a março contra junho a agosto).

---

## e. Capacidade instalada e saídas de contrato

**Número forte: a capacidade solar instalada da carteira passou de 70,7 MW para 148,2 MW (+110%) entre setembro de 2021 e maio de 2023.**

![Capacidade instalada por tipo de cliente](figuras/e_capacidade_instalada.png)

- **Casas:** de 25,1 para 60,5 MW (+141%); **empresas:** de 45,6 para 87,8 MW (+93%); **pontos de medição:** de 3.159 para 7.457 (+136%). A figura mostra a capacidade subindo em degraus.
- **Saídas:** há 767 quedas diárias de capacidade nos contratos, que somam 28.024 kW (28 MW), contra 104.435 kW de altas. Só 16,2% do volume das quedas tem uma alta equivalente no mesmo dia e condado. A maior parte das quedas, portanto, **não parece ser troca de um contrato por outro**, e é compatível com saída de contrato ou correção cadastral (interpretação: os dados não dizem o motivo).
- **Ressalva:** a hipótese H06 como um todo foi **inconclusiva**. Na parte das saídas, o teste **refutou** a ideia de que as quedas fossem migração entre contratos (a contrapartida cobre só 16,2% do volume); a leitura acima vem dessa refutação. O efeito de início de mês sobre a produção dependia de um único mês.

**Fonte:** capacidades e pontos calculados em `analises/gerar_analises.py` (`capacidade_mw_por_data`, `analises/calculos.py`, de `client.csv`, 01/09/2021 a 29/05/2023); quedas e altas em [H06](../hipoteses/resultados/H06-capacidade-degraus-mensais.md). A fase 0 cita 58 MW para as casas no fim do período; a conta do script dá 60,5 MW na última data (29/05/2023). O total de 148,2 MW é igual nas duas.

---

## f. Preço

**Número forte: na primavera de 2023, as 10% horas mais caras respondem por só 17% do custo do erro de previsão, e os 2 picos acima de 1.000 €/MWh são eventos reais.** Esse resultado vale para um período calmo (ver a ressalva abaixo).

![Preço da energia e quão mais cara é a hora cara](figuras/f_preco.png)

- **Os picos são reais e ficam nos dados.** Só 2 horas passam de 1.000 €/MWh (07/12/2021, às 8h locais, e 17/08/2022, às 18h locais). Ambas caem em dias em que o preço médio do dia era mais que o dobro da mediana dos 30 dias anteriores; a de 4.000 €/MWh tem análise do regulador da Estônia ([H15](../hipoteses/resultados/H15-picos-de-preco-reais.md)). Há também 36 horas de preço zero ou negativo, 26 delas em fins de semana, a maioria entre 11h e 16h locais, e 33 em abril e maio de 2023.
- **Concentração do custo:** usando o preço do dia como aproximação do custo do desbalanço, as 10% horas mais caras respondem por 15,7% a 17,2% do custo proxy de fevereiro a maio de 2023, e a escolha entre modelos é a mesma pelo erro em kWh ou pelo custo em euros ([H08](../hipoteses/resultados/H08-custo-desbalanco-ponderado.md)).
- **Ressalva importante: esse período foi calmo.** A razão entre o preço das horas caras e a mediana foi 1,95 nas janelas de teste, contra 3,36 na série inteira e 2,79 na crise de agosto a novembro de 2022. A concentração do custo **na crise de 2022 não foi medida**, então o resultado de 17% vale para a primavera de 2023, e não para um ano de preços turbulentos. Além disso, o preço de desbalanço real não está nos dados e o preço do dia seguinte é só uma aproximação.

**Fonte:** [H15](../hipoteses/resultados/H15-picos-de-preco-reais.md) e [H08](../hipoteses/resultados/H08-custo-desbalanco-ponderado.md). A linha de preços da figura sai de `electricity_prices.csv` (preços +1 h, alinhados à hora local, H27); as razões da figura vêm de H08.

---

## g. Erro em euros por hora do dia

**PENDENTE — depende do PR-04.**

Esta seção será preenchida com `resultados/previsoes_modelo.parquet` quando o PR-04 entrar. O arquivo terá o mesmo formato de `resultados/previsoes_baseline.parquet` (documentado em `resultados/FORMATO.md`), com `hora` (hora local de D) e `erro_eur` (|erro em kWh| × preço ÷ 1000). O plano:

- **Número forte (a definir):** a hora do dia em que o erro médio em euros é maior, e quanto ela pesa no total.
- **Figura (a definir):** erro médio em euros por hora do dia, para o modelo e para a linha de base, em `analises/figuras/g_erro_em_euros_por_hora.png`.
- **Fonte:** `resultados/previsoes_modelo.parquet` (PR-04).
- Ressalvas já conhecidas: o preço só existe até 30/05/2023 23h (CET), então o último dia fica sem erro em euros; nas horas de preço negativo o erro em euros sai negativo ([resultados/FORMATO.md](../resultados/FORMATO.md)); o preço de D entra só na avaliação, nunca como atributo do modelo.
