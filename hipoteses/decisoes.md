# Decisões do portão — hipóteses de nível A

Data: 2026-12-20
Base: resultados em `hipoteses/resultados/` (H14, H13, H01, H02, H16, H05, H06, H10, H18), PR [polianacanassa/enefit-case#4](https://github.com/polianacanassa/enefit-case/pull/4).
Estas decisões são da revisão humana no portão. As mudanças de código que delas decorrem viram tarefas de PR.

## 1. H01 — histórico de clima tratado como fuso fixo UTC+3 e convertido para a hora local (Europe/Tallinn)

**Resultado que motivou:** o clima medido (`historical_weather.csv`) casa melhor com a produção com +1 h no inverno nos dois anos (ganho de 0,05 a 0,06 na correlação) e sem deslocamento no verão. A previsão não tem deslocamento. ([resultado](resultados/H01-fuso-horario-clima.md))

**Opções avaliadas:**

- **A. Não corrigir.** Mantém o erro medido (perda de 0,05 a 0,06 na correlação com a produção no inverno).
- **B. Regra de fuso (escolhida).** Desloca 1 h só no período de horário padrão (cerca de 5/12 das linhas). O verão não muda. Nos 4 dias de troca de horário, cerca de 448 linhas (1 h × 112 pontos × 4) ficam duplicadas ou vazias e são tratadas como a própria troca.
- **C. Deslocar só nov–fev.** Cria descontinuidade em março e outubro, com metade do mês em cada fuso.
- **D. Descartar o histórico.** Perde os lags de clima medido, sem medir o efeito.

**Decisão:** B. O histórico é tratado como fuso fixo UTC+3 e convertido para a hora local da Estônia. No período de horário padrão (UTC+2) o rótulo de hora do histórico está 1 h à frente da hora local; a conversão é, portanto, subtrair 1 h do rótulo nesse período, o sentido que o teste mediu (alvo em t casa com a radiação rotulada t+1).

**Motivo:** uma regra única explica os dois resultados do teste (deslocamento no inverno e nenhum no verão), corrige só onde o erro foi medido, acompanha o calendário oficial da troca de horário, não descarta nenhum registro e não cria descontinuidade.

**Ressalvas:** a causa (fuso fixo UTC+3) é inferida, não confirmada. O impacto no erro do modelo será medido no PR-04, comparando o modelo com e sem a correção (MAE e euros). O script do PR-02 conta as linhas deslocadas.

## 2. H13 — radiação prevista negativa truncada em zero

**Decisão:** truncar em zero a radiação prevista negativa. ([resultado](resultados/H13-radiacao-negativa.md))

**Fundamento:** todos os negativos têm até 0,8 Wh/m² em módulo, e truncar não altera a correlação com a produção (diferença de 0,000000 nas quatro séries). A H13 foi refutada pela cláusula de vizinhança (6.986 negativos de radiação direta com vizinho acima de 50 Wh/m², 83% deles em bordas de nascer e pôr do sol). Como a magnitude é desprezível perto dos vizinhos, truncar não distorce o sinal.

**Nota:** o critério da hipótese não foi alterado. A truncagem é uma decisão de tratamento sustentada pela magnitude, não uma confirmação da hipótese.

## 3. H02 — descartar os 528 alvos nulos dos dias de troca de horário

**Decisão:** descartar as 528 linhas com `target` nulo (03:00 dos quatro dias de troca: 126 em 2021-10-31, 134 em 2022-03-27, 136 em 2022-10-30 e 132 em 2023-03-26), tanto no treino quanto na avaliação. ([resultado](resultados/H02-convencoes-tempo-precos-dst.md))

**Alinhamento de preço que o resultado da H02 implica:**

- O único valor de 4.000 €/MWh do arquivo está em `forecast_date` 2022-08-17 **17:00**, e o regulador da Estônia o situa às 18h–19h locais (EEST). O `forecast_date` dos preços está, portanto, **1 h atrás da hora local da Estônia**, compatível com CET/CEST (hora da Europa Central).
- Para alinhar o preço ao alvo (hora local EET/EEST), o que o resultado implica é **somar 1 h** ao `forecast_date`.
- O que reforça essa leitura: na primavera, o preço perde a hora das 02h e a previsão e o alvo têm a lacuna às 03h, uma diferença de 1 h entre as bases, no sentido de CET/CEST nos preços e EET/EEST no restante.

**O que ainda não sustenta essa leitura (a levar ao PR que tratar preços):**

- O perfil horário médio do preço correlaciona mais com o do consumo sem deslocamento (0,930) do que com +1 h (0,889), então esse segundo marco não corrobora a correção.
- O marco principal é um único evento, e as fontes divergem entre 17h–18h e 18h–19h.
- No outono os preços têm 24 horas no dia de troca (sem hora duplicada nem faltante), o que uma série em CET deveria também ter, mas não confirma a convenção.
- Esta decisão **não** manda aplicar o deslocamento: registra o alinhamento implicado. A aplicação, se houver, depende de um teste adicional e de decisão no portão.

**Atualização — H27 (2026-12-20):** o teste de estrutura de calendário, sem inferência estatística, resolveu o alinhamento ([resultado](resultados/H27-alinhamento-hora-precos.md)). Na primavera o preço perde a hora das 02h e a previsão e o alvo, a das 03h; somar 1 h ao `forecast_date` é o único deslocamento que leva as horas ausentes dos preços para as da previsão e do alvo (2 de 2). **Alinhamento adotado para o PR de tratamento de preços: somar 1 h ao `forecast_date` (CET/CEST → hora local da Estônia), o ano todo.** As horas de troca são tratadas como a própria troca. O perfil horário contra o consumo, que favorecia o deslocamento zero, fica sem peso por ser uma correlação agregada. O deslocamento não foi aplicado; é tarefa de PR.

## 4. H16 — a radiação entra no modelo de consumo

**Decisão:** a radiação (prevista, no relógio dos dados) entra como atributo do modelo de consumo. ([resultado](resultados/H16-consumo-liquido-autoconsumo.md))

**Fundamento:** o consumo medido já vem descontado do autoconsumo, com queda de 40% a 56% das 10h às 15h em dias claros a temperatura e tipo de dia constantes (efeito próprio das horas de sol, confirmado pelos placebos fora do sol). Consumo e produção tendem a errar na mesma direção em dias nublados.

**Nota:** a H16 foi refutada pela cláusula do gradiente com a capacidade (razão 1,15 nas residenciais). A capacidade por ponto não deve ser usada como modulador do efeito sem novo teste.

## 5. H10 — modelar em nível, com a capacidade como atributo

**Decisão:** o alvo do modelo fica em nível; `installed_capacity` e `eic_count` (foto de D-2) entram como atributos. Não se divide o alvo pelo denominador. ([resultado](resultados/H10-normalizar-alvo-capacidade.md))

**Fundamento:** o alvo normalizado não reduz o MAE em nenhuma das quatro janelas de 2023 (de −7% a −543% conforme a versão); a melhor variante (B_nw) empata com o nível (+1,4% na média, 1 de 4 janelas acima de 3%).

## 6. H18 confirmada — H24 liberada, com a duração do dia como controle

**Decisão:** H18 confirmada ([resultado](resultados/H18-aquecimento-eletrico-inverno.md)); a H24 está liberada para rodar. Antes do teste, a **duração do dia** foi acrescentada como variável de controle ao desenho da H24, nos dois modelos (linear em graus-dia e com faixas), e a mudança foi registrada em `hipoteses/H24-consumo-temperatura-nao-linear.md` (seção "Registro de mudança"). Os critérios de confirmação e de refutação da H24 não foram alterados.

**Motivo do controle:** o R² da H18 ficou no limite (0,51 nos dias úteis; 0,48 no fim de semana e 0,44 em feriado) e temperatura e duração do dia andam juntas ao longo do inverno; o teste da H18 não as separa.

**Estado:** a H24 ainda não foi executada.

# Decisões do portão — nível B e escopo do nível C

## 7. H03 refutada — fica o mapeamento por condado

**Decisão:** sem vizinhos e sem média nacional; o clima por ponto segue o mapeamento por condado. ([resultado](resultados/H03-cobertura-espacial-clima.md))

## 8. H12 refutada — sem correção de viés da previsão

**Decisão:** a previsão de radiação entra sem correção de viés. ([resultado](resultados/H12-correcao-vies-previsao-radiacao.md))

## 9. H11 confirmada — atributo de feriado entra no modelo

**Decisão:** o atributo de feriado (biblioteca `holidays`, país EE) entra no modelo. A versão da biblioteca (0.111 no teste) deve ser registrada. ([resultado](resultados/H11-feriados-estonia.md))

## 10. H04 confirmada — atributo de neve entra no modelo; H17 fora do escopo

**Decisão:** o atributo de neve entra no modelo. A H17 fica liberada pela confirmação da H04, mas **fora do escopo por prazo**. ([resultado](resultados/H04-neve-paineis.md))

## 11. H22 inconclusiva — decisão adiada para o PR-04

**Decisão:** o desenho comparou modelos com capacidade desigual (600 árvores contra 300), então o resultado não separa o efeito da separação do efeito de capacidade. A escolha entre modelo único e modelos separados será decidida no **PR-04, com capacidade igual**. ([resultado](resultados/H22-modelos-separados.md))

## 12. H24 confirmada pela letra — base dos graus-dia a validar no PR-04

**Decisão:** a H24 está confirmada pela letra do critério, mas o ganho vem principalmente da **base dos graus-dia**, e não da forma em faixas. A sensibilidade que mostra isso (base de 10 °C contra 15 °C) foi feita **depois** do resultado e está fora do critério. A base de 10 °C contra 15 °C será **validada no PR-04, fora da amostra**. ([resultado](resultados/H24-consumo-temperatura-nao-linear.md))

## 13. Escopo do nível C

**Decisão:** do nível C foram testadas só as de custo baixo: **H08, H20 e H15**. As demais (**H23, H17, H19, H07, H09, H21, H25 e H26**) ficam fora **por prazo, não por falta de mérito**, e vão para estudos futuros.

## 14. H15 confirmada — os picos de preço ficam no dado, e o custo em euros é reportado com e sem a hora de 4.000 €/MWh

**Decisão:** os dois picos (4.000 €/MWh em 2022-08-17, 18h local, e 1.000,07 €/MWh em dezembro de 2021) ficam no dado, sem tratamento de outlier. O custo em euros é reportado **com e sem a hora de 4.000 €/MWh**: `erro_eur_total` e `erro_eur_total_sem_pico` (preço < 4.000 €/MWh), implementados no PR-03 (`src/validacao/metricas.py`). A mesma regra vale para o PR-04 e para o painel. A hora de 1.000,07 €/MWh fica fora do período das janelas atuais e não entra no corte. ([resultado](resultados/H15-picos-de-preco-reais.md))

**Limitação registrada:** só duas horas passam de 1.000 €/MWh, então a conclusão vale para esses dois casos. A hora de dezembro de 2021 não tem fonte externa verificada e passa pela elevação do dia.

# Decisões do portão — achado do QA do PR-02

## 15. Truncar em zero o `snowfall` e a `total_precipitation` previstos, no mesmo padrão da radiação (H13)

**Origem:** o QA do PR-02 (`agentes/registro/PR-02/qa.md`) deixou um teste vermelho de propósito, `test_neve_acumulada_nao_e_negativa`: a previsão traz `snowfall` com ruído numérico negativo, e `neve_acumulada_cm` ficava entre −0,0019 e 0 cm em 180 condado-dias. A verificação da mesma coluna mostrou o mesmo ruído em `total_precipitation`. A H04 foi confirmada sem truncar, e nenhuma hipótese aprovada trata esse ruído; esta decisão cobre a lacuna.

**Opções avaliadas:**

- **A. Truncar em zero no tratamento da previsão (escolhida).** Antes da média por condado, junto com a radiação.
- **B. Não truncar e documentar.** Exigiria trocar o teste por uma tolerância arbitrária e deixaria `previsao_condado.snowfall` negativo para todo consumidor futuro.
- **C. Truncar só dentro da neve acumulada.** Corrigiria o atributo da neve e deixaria a coluna do condado negativa.

**Decisão:** A. `snowfall` e `total_precipitation` previstos são truncados em zero em `tratar_previsao`.

**Evidência (reproduzível):** `tests/test_dados_integracao.py::test_truncar_a_neve_prevista_nao_muda_com_neve_e_o_desvio_e_minimo` recalcula a neve a partir do CSV bruto com e sem a truncagem.

- Valores truncados: 36.466 de `snowfall` (mínimo −3,8e-6 m) e 79.808 de `total_precipitation` (mínimo −1,5e-5 m), de 3.424.512 linhas. O histórico não tem negativo em `snowfall`, `rain` nem nas radiações (`temperature` e `dewpoint` têm negativos físicos, e não são tocados).
- Desvio no atributo: o valor contínuo muda em 2.815 dos 10.192 condado-dias, no máximo 0,0023 cm (limite do teste: 0,003 cm). Os 180 negativos somem.
- **`com_neve` não muda em nenhum dos 10.192 condado-dias** (49,4% de nov–mar antes e depois). Como o limiar é 1 cm, o atributo binário calculado pelo pipeline não muda. A H04 usou a própria definição de neve, com outro corte de horário (10h local no inverno), então "o resultado da H04 não é afetado" é uma inferência, que o PR-04 confirma rodando o modelo com e sem a truncagem.

**Ressalvas:**

- É um tratamento por analogia com a H13 (ruído numérico minúsculo, truncar não distorce o sinal); não é uma hipótese confirmada.
- A H04 foi medida sem a truncagem. O PR-04 deve rodar o modelo de inverno com e sem ela, como faz com a conversão de fuso.
- A média por condado de valores truncados tem viés positivo de ordem 1e-3 cm.

# Decisões do portão — PR-04

## 16. H01: correção de fuso do histórico mantida por prazo, apesar do resultado do inverno

**Resultado que motivou** (`docs/modelo.md`, seção 5): na comparação com e sem a correção, a correção piora o inverno, a única estação em que ela muda as horas, em 0,275 kWh de MAE (33,372 contra 33,097; intervalo de 95% por dia de +0,09 a +0,45, que não inclui zero). Trocar a semente no inverno muda o MAE em 0,005 kWh. No total (426 dias) a diferença é +0,11 kWh (intervalo de −0,03 a +0,25) e em euros 0,03%: inconclusiva.

**Opções:** A. manter a decisão 1; B. desligar a correção no modelo; C. manter e revisar com mais sementes.

**Decisão:** manter a correção (decisão 1 inalterada) **por prazo**. A revisão (várias sementes, hora de cada atributo `hist_*`, efeito no inverno) fica nas pendências de `agentes/evolucao-processo.md`.

**Ressalvas:** uma só semente por variante; o modelo usa o clima medido só com 48 h de defasagem (0,2% do ganho); a explicação de por que a correção não ajuda aqui não foi testada. A atualização acima da decisão 1 ("o impacto no erro do modelo será medido no PR-04") está cumprida por este registro.

## 17. Decisão 15 (truncagem de neve) dispensada por prazo; decisão 11 continua aberta

**Decisão 15:** a exigência de rodar o modelo de inverno com e sem a truncagem de `snowfall` e `total_precipitation` previstos foi **dispensada por prazo** no PR-04. A truncagem continua aplicada; o efeito no modelo não foi medido (inferido como desprezível: `com_neve` não muda e a neve responde por 0,1% do ganho).

**Decisão 11:** a escolha entre modelo único e modelos separados (H22) **continua aberta**. O PR-04 usa modelo único porque a tarefa deixou os separados fora do escopo, sem resolver a decisão.
