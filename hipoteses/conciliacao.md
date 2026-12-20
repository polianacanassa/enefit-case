# Conciliação das hipóteses: fase 0 × pesquisador (rodada 1)

Compara as 27 hipóteses de `docs/fase-0/fase-0.md` (F1–F27) com as 12 do pesquisador (`hipoteses/H01`–`H12`).
As listas foram feitas de forma independente: o pesquisador não leu a fase 0. Este documento só compara. Não altera nenhuma hipótese e não cria novas.

Legenda da correspondência: **total** = mesma pergunta; **parcial** = perguntas vizinhas, com diferença de escopo ou de teste que a decisão precisa resolver.

## 1. Encontradas pelos dois

| Fase 0 | Pesquisador | Correspondência | Diferença a registrar |
| --- | --- | --- | --- |
| F1 Produção de madrugada é geração não solar ou artefato | H05 Produção noturna não é fotovoltaica | total | H05 já traz o teste (dez–jan, controle com deslocamento de ±2 h) e liga a H01: se for artefato de fuso, a correção é outra. |
| F2 Preços estão no horário da Europa Central | H02 `forecast_date` dos preços não está em hora local; DST inconsistente entre bases | total | H02 acrescenta um marco externo (pico de 4.000 €/MWh em 17/08/2022) e inclui o DST das quatro bases. |
| F3 Previsão do tempo está no horário da Europa Central | H01 Clima (previsão e histórico) fora da referência de hora do alvo | parcial | H01 inclui também o histórico. **A fase 0 já registra um resultado contrário:** a correlação radiação×produção é máxima sem deslocamento (0,875 na previsão, 0,877 no medido). H01 só confirma se a defasagem ótima for diferente de zero. O critério de H01 foi escrito sem esse dado e deve ser reconciliado antes da aprovação. |
| F6 Quedas diárias de capacidade são saídas de contrato ou correções | H06 Capacidade muda em degraus no dia 1 e a foto de D-2 fica defasada | parcial | F6 pergunta a natureza das 776 quedas. H06 pergunta o efeito dos degraus mensais sobre o erro nos dias 1 e 2. Os dois partem do mesmo achado (`client.csv`) e não se excluem. |
| F10 Neve sobre os painéis reduz a produção no inverno | H04 Zeros de inverno ao meio-dia vêm de neve acumulada | total | H04 define o atributo de neve acumulada e o critério numérico. |
| F13 Queda do consumo empresarial vem da crise ou de clientes menores | H09 Crise de 2022 reduziu o consumo por cliente | parcial | F13 é sobre empresas (−15%, jan/22 a jan/23). H09 testa residenciais ajustados por temperatura e leva a conclusão para a janela de treino. |
| F15 Clientes de preço horário deslocam consumo para horas baratas | H07 Clientes spot deslocam consumo; preço de D-1 ajuda a prever | total | H07 separa o passo explicativo (preço de D, só para medir) do preditivo (preço de D-1, válido no relógio). |
| F17 O mesmo erro em MWh custa mais nas horas caras | H08 Custo se concentra em poucas horas; MAE × custo decidem diferente | total | H08 aponta que o preço de desbalanço não está nos dados e usa o preço do dia seguinte como proxy. |
| F19 Prever por kW instalado remove o efeito do crescimento | H10 Alvo normalizado (kW instalado, por ponto de medição) | total | H10 inclui o consumo por ponto de medição e o critério de 3% em 3 de 4 janelas. |

Correspondências mais fracas, a decidir na aprovação:

- **F22** (dar mais peso às horas caras no treino) × **H08**: H08 trata da métrica de avaliação e só menciona o treino ponderado de passagem. F22 pode virar hipótese própria, depois de H08.
- **F14** (correlação preço×consumo é causada pelo frio) × **H07**: H07 mede o desvio em relação ao perfil da mesma unidade, mês e tipo de dia, mas não controla a temperatura de forma explícita. O controle da F14 é a pré-condição para ler H07.

## 2. Só na fase 0

| # | Hipótese | Grupo | Observação |
| --- | --- | --- | --- |
| F4 | Radiação negativa é ruído de arredondamento | Dados | Verificação barata (truncar em zero). |
| F5 | A unidade do alvo é kWh | Dados | A documentação não informa. Condiciona a conversão do erro em euros, ou seja, H08 também. |
| F7 | Os picos de preço (4.000 €/MWh) são eventos reais | Dados | H02 usa o pico de 17/08/2022 como marco, mas não pergunta se ele é outlier ou evento real. |
| F8 | O consumo medido já vem descontado do que o cliente gera e usa na hora | Físico/clientes | Afeta a leitura de todo o consumo (H07, H09, H11). |
| F9 | Segmentos rendem abaixo do esperado para a radiação recebida | Físico/clientes | Pergunta de negócio (manutenção). |
| F11 | Os painéis degradam, e alguns segmentos mais | Físico/clientes | A própria fase 0 aceita "os dados não permitem afirmar" (20 meses). |
| F12 | O consumo residencial de inverno é puxado por aquecimento elétrico | Físico/clientes | Define a temperatura como variável central do consumo. |
| F16 | Na primavera e no verão, a carteira vende ao meio-dia e compra à noite | Mercado/negócio | Descritiva, sem hipótese de modelo. |
| F18 | O preço de D é parcialmente previsível às 11h | Mercado/negócio | Condição para concentrar precisão nas horas críticas. H07 e H08 só usam o preço de D-1 ou do dia seguinte. |
| F20 | Modelos separados para produção e consumo funcionam melhor | Modelagem | H10 normaliza os dois alvos, mas não compara modelos separados e conjunto. |
| F21 | A validação precisa incluir primavera e verão | Modelagem | É decisão de desenho da validação. |
| F23 | Refazer a previsão no intradiário e escolher modelo por custo-benefício | Modelagem | A própria fase 0 diz que é visão de produto e não se aplica ao case. |
| F24 | Prosumidores residenciais moram fora do aquecimento distrital | Físico/clientes | Premissa de F12 e F25. Não é testável com os dados, só com fontes externas. |
| F25 | A relação consumo×temperatura é não linear | Físico/clientes | Pede faixas de temperatura no modelo. |
| F26 | Parte dos segmentos "empresa" é condomínio residencial | Físico/clientes | Muda a leitura de empresa contra residência. Os dados provavelmente não permitem separar. |
| F27 | Condados urbanos têm perfil diferente dos rurais | Físico/clientes | Condado como variável de perfil. |

## 3. Só no pesquisador

| # | Hipótese | Grupo | Observação |
| --- | --- | --- | --- |
| H03 | Agregação espacial mais ampla do clima (vizinhos ou média nacional) reduz o erro | Modelagem | A fase 0 registra o achado (49 de 112 pontos com condado; condado 12 sem estação), mas não formula a hipótese. |
| H11 | Feriados estonianos (Jaanipäev, Natal) reduzem o consumo e um atributo de feriado reduz o erro | Físico/clientes | O calendário é conhecido com antecedência, então o atributo é válido no relógio. O link do Riigi Teataja não foi aberto. |
| H12 | A previsão de radiação de D tem viés corrigível com o histórico até D-1 10h | Modelagem | Interage com H01 e H03. |

## Leitura da conciliação

- **Cobertura mútua:** 9 das 12 hipóteses do pesquisador têm correspondente na fase 0, e 9 das 27 da fase 0 têm correspondente no pesquisador. Seis são correspondências totais (F1/H05, F2/H02, F10/H04, F15/H07, F17/H08, F19/H10) e três são parciais (F3/H01, F6/H06, F13/H09). Além dessas nove, F14 e F22 têm só uma ligação fraca (com H07 e H08) e foram contadas entre as que só existem na fase 0, ou seja, 18 das 27.
- **Perfis diferentes:** a fase 0 é forte em perguntas físicas e de negócio (F8, F9, F12, F24–F27) e fraca em modelagem de dados e clima. O pesquisador cobre melhor clima, calendário e métrica, e quase nada de interpretação física do consumo.
- **Tensão registrada:** F3 e H01 divergem. A fase 0 já mediu a correlação sem deslocamento e H01 só confirma com deslocamento. Resolver antes de H03, H05, H07 e H12, que dependem de H01.
- **Dependências entre listas:** F5 (unidade do alvo) condiciona H08; F8 condiciona a leitura de H07, H09 e H11; F14 condiciona H07; H02 e H01 condicionam F2 e F3.
- **Hipóteses que os dados provavelmente não permitem responder:** F11, F24 e F26. A própria fase 0 reconhece o limite de F11.
- **Pendências (no momento da conciliação):** todas as hipóteses estavam com status de proposta. O portão da hipótese está registrado abaixo.

## Decisão do portão

Decisão humana do portão da hipótese, registrada em 2026-12-20. Nenhum teste foi rodado nesta etapa: só os arquivos de hipótese foram ajustados.

### Lista final: 26 hipóteses, todas com status `aprovada`

**Combinadas (ID H mantido, F citado na Origem):**

| ID | Combina com | Observação |
| --- | --- | --- |
| H01 | F3 | Reescrita como teste de confirmação: deslocamentos de −3 a +3 h, previsão e medido separados, inverno e verão separados. Refuta se o melhor deslocamento for zero em ambas as estações. A observação da fase 0 (correlação máxima sem deslocamento) só definiu a margem de desempate de 0,01. |
| H02 | F2 | Teste explícito de CET/CEST nos preços. |
| H04 | F10 | |
| H05 | F1 | |
| H06 | F6 | Parte A (efeito dos degraus) e parte B (natureza das quedas), cada uma com critério próprio. |
| H07 | F15 | |
| H08 | F17 | Acrescenta a razão preço das horas caras ÷ mediana. |
| H09 | F13 | Cobre empresas e residenciais, com painel balanceado para separar comportamento de composição. |
| H10 | F19 | |

**Mantidas só do pesquisador:** H03, H11 (calendário pela biblioteca Python `holidays`, país EE), H12.

**Novas a partir da fase 0 (H13 em diante), com critérios escritos:**

| ID | Origem | ID | Origem |
| --- | --- | --- | --- |
| H13 | F4 | H20 | F16 |
| H14 | F5 | H21 | F18 |
| H15 | F7 | H22 | F20 |
| H16 | F8 | H23 | F22 |
| H17 | F9 | H24 | F25 |
| H18 | F12 | H25 | F26 |
| H19 | F14 | H26 | F27 |

H25 (F26) tem o critério escrito como "compatível com", e o resultado não prova que um segmento é condomínio.

### Sequenciais (a segunda só roda se a primeira confirmar)

| Primeira | Segunda | Registrado em |
| --- | --- | --- |
| H08 (F17) | H23 (F22) | H08 e H23 |
| H19 (F14) | H07 (F15) | H19 e H07 |
| H18 (F12) | H24 (F25) | H18 e H24 |
| H04 (F10) | H17 (F9) | H04 e H17 |

### Nível

- **A:** H01, H02, H05, H06, H10, H13 (F4), H14 (F5), H16 (F8), H18 (F12).
- **B:** H03, H04, H11, H12, H22 (F20), H24 (F25).
- **C:** H07, H08, H09, H15 (F7), H17 (F9), H19 (F14), H20 (F16), H21 (F18), H23 (F22), H25 (F26), H26 (F27).

### Fora da lista

- **F21 não vira hipótese.** Requisito de validação do PR-03: a validação deve incluir primavera e verão, porque é aí que estão o maior erro absoluto e a maior capacidade instalada; uma validação só de inverno subestimaria o erro.
- **Saem F11, F23 e F24**, por baixo impacto para o case.

## Observações

O pesquisador cobriu pouco o consumo, que é o alvo obrigatório do case. Na lista original, só H07, H09 e H11 têm o consumo como alvo principal, e H10 mistura os dois alvos. As causas candidatas abaixo ficam para investigar, sem correção agora:

1. O prompt do pesquisador não diz que o modelo obrigatório é o de consumo.
2. Quase todas as anomalias visíveis nos dados são de produção (valores noturnos, zeros de inverno, capacidade, radiação, fuso), e a exploração parte das anomalias.
3. Na fase 0, houve direção humana sobre o consumo (F12, F13, F24 a F27), e o pesquisador rodou sem diálogo.
