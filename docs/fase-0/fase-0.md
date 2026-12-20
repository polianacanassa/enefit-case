# Fase 0: pré-exploração do case Enefit

## O mercado

A Enefit pode adquirir hoje, em um leilão, a energia de cada hora de amanhã. O que errar nessa previsão é acertado depois a um preço pior: é o desbalanço, o custo que a previsão quer reduzir.

**O produto negociado** é volume de energia (MWh) entregue numa hora específica, numa zona (Estônia). Cada hora do dia seguinte é um produto separado, com preço próprio. A capacidade instalada (kW) não é negociada: descreve os clientes. kW é potência (velocidade do fluxo); kWh e MWh são energia (quantidade).

**A sequência de um dia** (horário da Estônia; horários do leilão a confirmar):

| Quando | O que acontece |
| --- | --- |
| D-1, até \~11h | A Enefit prevê consumo e injeção dos clientes para cada hora de D |
| D-1, até \~13h | Fecha o leilão do dia seguinte (Nord Pool): ofertas de compra e venda por hora |
| D-1, \~13h45 | A bolsa publica um preço por hora (o que está em `electricity_prices.csv`) |
| D-1, tarde, até perto da entrega | Mercado de ajuste (intradiário): pregão contínuo para corrigir posições, com menos liquidez e preço pior |
| Dia D | Entrega: as usinas injetam o que venderam numa rede comum; os medidores registram o real |
| Depois de D | O operador da rede (Elering) compara negociado e real, hora a hora, e acerta o desbalanço |

**Como o preço se forma.**

As ofertas de venda são ordenadas da mais barata à mais cara, e a bolsa aceita até cobrir a procura da hora. O preço do último aceito (a “nota de corte”) é pago a todos. Por isso as usinas a gás, frequentemente as últimas necessárias, puxam o preço, e o preço do gás importa. Preços negativos surgem quando há quem prefira pagar a desligar: térmicas que demoram e gastam para religar, renováveis com subsídio por MWh produzido, usinas que também fornecem calor.

**O desbalanço**

Desbalanço = real − (comprado no leilão + ajustes no intradiário). Faltou energia: o operador aciona reservas caras e cobra depois. Sobrou: a rede absorve e paga pouco. Energia não é estocável em escala, então a sobra das 13h não pode ser vendida no dia seguinte.

Errar para os dois lados dá prejuízo. Por isso, a métrica da competição (MAE) pune os dois erros igualmente, e o mesmo erro em MWh custa mais nas horas caras.

**Posição líquida não é desbalanço**

Posição líquida = consumo − injeção dos clientes: indica se a empresa compra ou vende naquela hora. Desbalanço = previsto − real: diz o quanto a previsão errou. Ambos podem ter qualquer sinal.

## Os prosumidores

Prosumidores são clientes que consomem e também produzem energia, quase sempre com painéis solares. São o grupo mais difícil de prever, porque a produção depende das nuvens de amanhã.

- **Pessoa física e jurídica.** Ambos aparecem nos dados (`is_business`). Empresas têm instalações bem maiores: cerca de 32 a 88 kW por ponto de medição, contra 10 a 11 kW nas residências.
- **Dados agregados.** A menor unidade é o segmento (condado × empresa ou residência × tipo de contrato), não o cliente individual. São 69 segmentos.
- **Comprador e vendedor no mesmo dia.** Dentro de uma hora, a injeção de uns clientes abastece o consumo de outros, e a empresa só vai ao mercado com a diferença. À noite ela compra. Ao meio-dia, com sol, pode vender. No inverno é quase só compradora.
- **O peso da produção cresceu rápido.** Somando o mês inteiro, a produção da carteira passou de 42% do consumo em maio/22 para 91% em maio/23 e caiu para menos de 1% em dezembro. O risco da previsão migra para a produção solar.
- **O que reduz o rendimento dos painéis:** nuvens, neve sobre os painéis, sujeira, degradação natural e falhas de equipamento. Nos dados agregados, a falta de manutenção de um cliente se perde na média. O que aparece é o efeito sistemático.

## Uso de energia na Estônia

A maioria da população não aquece a casa com eletricidade, mas os prosumidores provavelmente são exceção, porque tendem a morar em casas fora da rede de aquecimento distrital.

**Aquecimento**

- O aquecimento distrital (água quente distribuída por tubulação a partir de uma central) atende cerca de 62% da população ([Euroheat](https://archive.euroheat.org/?p=2558)). Um operador do setor diz que o aquecimento é usado em pelo menos oito meses do ano, num volume duas vezes maior que o de eletricidade ([Utilitas](https://utilitas.ee/en/district-heating-and-cooling/)).
- Em 2018, dentro de casa, o aquecimento de ambiente respondia por 59% do consumo residencial, a água quente por 16%, cozinhar por 17% e os eletrodomésticos por 9% ([PowerPoor, perfil da Estônia](https://powerpoor.eu/sites/default/files/2022-07/estonia-country-profile-english.pdf)). Outra fonte da mesma base aponta 72% para aquecimento em 2023, com correção climática ([Odyssee-Mure](https://www.odyssee-mure.eu/publications/efficiency-trends-policies-profiles/estonia.html)).
- A eletrificação está em curso: a parcela de eletricidade em eletrodomésticos e iluminação por domicílio subiu 7,6 pontos com a difusão das bombas de calor, enquanto a energia para água quente e para cozinhar caiu (Odyssee-Mure).
- A lenha tem peso histórico no aquecimento e na cozinha de casas, segundo um estudo de 2008 ([INFORSE](https://www.inforse.org/europe/pdfs/Estonia-note.pdf)). O dado é antigo.

**Quem tem painel solar**

- Em 2022, o governo destinou 8 milhões de euros à eficiência energética de casas pequenas, com ênfase em painéis solares e isolamento, para casas construídas antes de 2000. Também houve subsídio solar para associações de apartamentos ([IEA](https://www.iea.org/policies/15108-eur-8-million-for-small-houses-energy-efficiency)).
- Em 2022, a distribuidora Elektrilevi contava com cerca de 7.200 produtores privados, dos quais 6.600 microprodutores, com equipamentos de até 15 kW ([ERR](https://news.err.ee/1608828487/research-education)).
- Um estudo do Foresight Center, reportado pela ERR, diz que a produção própria cobre cerca de um quarto do consumo desses domicílios e que o excedente vai para a rede em apenas 13% das horas do ano. Os preços costumam ser mais baixos nos dias de sol, o que reduz a vantagem do painel ([ERR](https://news.err.ee/1609240560/domestic-electricity-independence-in-estonia-rises-while-cost-benefit-falls)).
- A estatística oficial conta a eletricidade vendida a associações de apartamentos como consumo doméstico ([Statistics Estonia](https://stat.ee/sites/default/files/kysimustikud/2025/20409138525_Questionnaire_as_a_PDF_file_en.pdf)). Para uma distribuidora, porém, o condomínio é uma pessoa jurídica.

**Indústria**

- A Estônia depende do xisto betuminoso produzido no próprio país, concentrado no nordeste (condado de Ida-Viru), que domina a geração de eletricidade ([IEA](https://www.iea.org/news/new-iea-policy-review-offers-recommendations-for-estonias-energy-transition)).
- A indústria caiu de 23,6% para 13,9% do consumo final de energia entre 2000 e 2021 ([Odyssee-Mure, perfil 2024](https://www.odyssee-mure.eu:443/publications/efficiency-trends-policies-profiles/estonia-country-profile-english.pdf)). Os dados do case são só de prosumidores, então a indústria pesada pesa pouco aqui.

**Estação, renda e região**

- Com dias curtos e frio, o aquecimento aumenta o uso de eletricidade e eleva os preços nos picos da manhã e da noite, segundo a Eesti Energia ([ERR](https://news.err.ee/1609851744/november-to-bring-colder-weather-and-higher-heating-related-power-costs)). O recorde nacional de consumo, 1.594,7 MW, ocorreu num dia de inverno, às 11h ([ERR](https://news.err.ee/1609211773/estonia-sets-new-national-record-for-electricity-consumptio)).
- Em 2015, o quintil mais pobre gastava 16% da renda com energia, contra 7% na média da UE. Nas áreas urbanas, é mais difícil manter a casa aquecida; nas rurais, há atrasos no pagamento das contas ([EPOV](https://energy-poverty.ec.europa.eu/system/files/2024-05/epov_member_state_report_-_estonia.pdf)).
- Em 2023, cerca de 35 mil domicílios viviam em pobreza energética, o que corresponde a 5,4% do total, segundo a definição oficial ([EPAH](https://energy-poverty.ec.europa.eu/sites/default/files/country_fiches/EPAH-Countryfiche_Estonia.pdf)).

## O relógio dos dados

Para prever o dia D, só vale o que estava disponível às 11h de D-1. Essa regra governa todos os atributos e a validação do modelo.

Cada tabela da competição traz um `data_block_id`: linhas com o mesmo número são o que se sabia às 11h da véspera de um dia D. As defasagens abaixo foram lidas na estrutura dos arquivos durante a varredura inicial de 17/12:

| Base | Disponível para prever D | Motivo |
| --- | --- | --- |
| `train.csv` (alvo) | até D-2 | a medição de D-1 ainda não está consolidada às 11h; o `revealed_targets` (arquivo de exemplo da API da competição) mostra a mesma defasagem. |
| `client.csv` | foto de D-2 | mesma defasagem |
| `electricity_prices.csv` | preços horários de D-1 | os preços de D só saem por volta de 13h45, depois da previsão |
| `gas_prices.csv` | D-1 | mesma lógica |
| `historical_weather.csv` | D-2 às 11h até D-1 às 10h | medição até a hora anterior à previsão |
| `forecast_weather.csv` | rodada de D-1; o dia D cai em `hours_ahead` 22–45 | é a única fonte para o tempo de D. |

Consequências:

- **Lag** é usar um valor passado como pista. Um lag menor que 48h sobre o alvo usaria uma medição que às 11h de D-1 não existe.
- **Vazamento** é treinar com informação que o modelo não terá na vida real: ele fica ótimo no teste e piora em produção.
- O tempo do dia D só pode vir da previsão meteorológica. Treinar com o tempo medido de D daria ao modelo uma previsão perfeita que nunca existirá.

## Varredura inicial dos dados

**train.csv** — 2,02 milhões de linhas, 69 segmentos, de 01/09/2021 a 31/05/2023.

- 528 valores nulos no alvo, todos às 3h, nos 4 dias de troca de horário (quando a hora some ou se repete).
- Os segmentos sempre nascem no dia 1º de cada mês (o 68 aparece em nov/22). Outros somem (26, 41, 44 e 47), e 6 têm buracos. O teste da competição tem 65 segmentos.
- Estranhezas: há produção maior que zero de madrugada. No inverno, cerca de 0,7% da produção do dia cai em cada hora, inclusive à noite.

**client.csv** — 41.919 linhas, uma por dia e por segmento, com pontos de medição (EIC) e capacidade solar instalada (kW).

- Começa no bloco 2: os 2 primeiros dias do `train` não têm dados de cliente. Em outros 58 casos, o segmento aparece no `train` antes de aparecer no `client`.
- A capacidade não só cresce: há 776 quedas diárias, a maior de −1.254 kW.
- A capacidade instalada passou de 70,7 para 148,2 MW, e os EICs, de 3.159 para 7.457. O residencial cresceu mais rápido (de 25 para 58 MW).

**electricity\_prices.csv** — preço horário do leilão.

- Vai de −10 a 4.000 €/MWh. O pico foi em 17/08/2022, durante a crise de energia. Há 36 horas com preço zero ou negativo.
- Estranho: as horas faltantes são as 2h dos dias de troca de horário, enquanto no `train` o buraco fica às 3h.

**gas\_prices.csv** — preço diário (mínimo e máximo), completo, sem anomalias. Mostra a crise de 2022.

**weather\_station\_to\_county\_mapping.csv**

- Só 49 dos 112 pontos da grade têm condado; os demais caem no mar, na Letônia ou na Rússia.
- O condado 12 (UNKNOWN) não tem nenhuma estação.
- As coordenadas têm ruído de ponto flutuante (58.49999999) e precisam ser arredondadas.

**historical\_weather.csv** — 112 pontos por hora, sem buracos.

- Uma hora tem linhas a mais: a da troca de horário.
- As unidades diferem da previsão: nuvens em %, neve em cm.

**forecast\_weather.csv** — 781 MB, 637 blocos de 5.376 linhas, sem buracos.

- A rodada aparece às 01h no inverno e às 02h no verão, o que bate com o horário da Europa Central, uma hora atrás do estoniano.
- Por causa da troca de horário, há 448 chaves duplicadas, e em 31 mil linhas a hora prevista não é igual à rodada mais `hours_ahead`.
- Há entre 41 e 61 mil valores de radiação levemente negativos (mínimo −0,77 Wh/m², contra máximos de 954) e 2 valores nulos.
- Alinhamento: deslocando o relógio do tempo de −3h a +3h em relação à produção, a correlação entre radiação e produção por kW instalado foi máxima sem deslocamento (0,875 na previsão, 0,877 no tempo medido). Isso contradiz a observação sobre o fuso e deixa a questão em aberto.

**Agregados de negócio**

- Rendimento solar: cerca de 3,4 a 3,9 kWh/kW/dia nos meses de pico e cerca de 0,03 em dezembro.
- O consumo residencial por ponto é 4 a 5 vezes maior no inverno do que no verão.
- O consumo empresarial por ponto caiu cerca de 15% entre jan/22 e jan/23.
- A correlação entre preço e consumo ficou levemente positiva, mesmo nos contratos de preço horário e mesmo comparando dentro da mesma semana e hora. Provavelmente o frio aumenta consumo e preço ao mesmo tempo, e isso não é uma reação ao preço.

## Hipóteses da fase 0

| # | Hipótese | Grupo | Origem | Por que importa | Prioridade |
| --- | --- | --- | --- | --- | --- |
| 1 | A produção de madrugada é geração não solar ou artefato de medição | Dados | Varredura do `train.csv` | Sem sol, deveria ser zero: pede tratamento ou explicação | a definir |
| 2 | Os preços de energia estão no horário da Europa Central | Dados | Horas faltantes às 2h, contra 3h no `train` | Preço deslocado em 1h distorce a relação com o alvo; estimar impacto | a definir |
| 3 | A previsão do tempo também está no horário da Europa Central | Dados | Rodada às 01h/02h no `forecast_weather.csv` | Contradiz o alinhamento; tempo deslocado prejudica a variável mais importante | a definir |
| 4 | A radiação negativa é ruído de arredondamento e só ocorre perto de zero | Dados | Negativos no `forecast_weather.csv` | Truncar em zero e justificar | a definir |
| 5 | A unidade do alvo é kWh | Dados | A documentação não informa | Interpretação e conversão do erro em euros | a definir |
| 6 | As quedas diárias de capacidade são saídas de contrato ou correções | Dados | 776 quedas no `client.csv` | Afeta a normalização pela capacidade | a definir |
| 7 | Os picos de preço (4.000 €/MWh) são eventos reais | Dados | Data coincide com a crise de 2022 | Decidir se fica ou sai como outlier | a definir |
| 8 | O consumo medido já vem descontado do que o cliente gera e usa na hora | Físico/clientes | Funcionamento do medidor do prosumidor; o estudo do Foresight Center é compatível | A radiação também explicaria o consumo; num dia nublado, os dois erros vão na mesma direção | a definir |
| 9 | Segmentos rendem abaixo do esperado para a radiação recebida | Físico/clientes | Pergunta sobre manutenção dos painéis | Pergunta de negócio e possível atributo de eficiência | a definir |
| 10 | A neve sobre os painéis reduz a produção no inverno | Físico/clientes | Conversa sobre manutenção | Pode ser a maior perda de rendimento na Estônia | a definir |
| 11 | Os painéis degradam, e alguns segmentos degradam mais | Físico/clientes | Desdobramento da 9 | Resposta aceitável: os dados não permitem afirmar (só 20 meses; instalações novas mascaram as antigas) | a definir |
| 12 | O consumo residencial de inverno é puxado por aquecimento elétrico | Físico/clientes | Consumo por ponto 4 a 5 vezes maior no inverno | Temperatura como variável central do consumo | a definir |
| 13 | A queda do consumo empresarial por ponto vem da crise ou da entrada de clientes menores | Físico/clientes | Queda de cerca de 15% entre jan/22 e jan/23 | Interpretação da tendência e da normalização | a definir |
| 14 | A correlação positiva entre preço e consumo é causada pelo frio | Mercado/negócio | Agregados da varredura | Análise de preço sem controle pelo tempo engana | a definir |
| 15 | Clientes com contrato de preço horário deslocam consumo para horas baratas | Mercado/negócio | Comportamento esperado que não apareceu | Alavanca de negócio e variável do modelo | a definir |
| 16 | Na primavera e no verão, a carteira vende ao meio-dia e compra à noite | Mercado/negócio | Razão produção/consumo de 42% para 91% | Mostra que o risco mudou de natureza | a definir |
| 17 | O mesmo erro em MWh custa muito mais em euros nas horas caras | Mercado/negócio | Entendimento do desbalanço | Métrica de negócio além do MAE | a definir |
| 18 | O preço de D é parcialmente previsível às 11h | Mercado/negócio | Às 11h não se sabe quais horas serão caras | Condição para concentrar precisão nas horas críticas | a definir |
| 19 | Prever por kW instalado e por capacidade remove o efeito do crescimento | Modelagem | Primeira proposta de modelagem | A capacidade dobrou no período | a definir |
| 20 | Modelos separados para produção e consumo funcionam melhor | Modelagem | Primeira proposta de modelagem | Causas diferentes: sol contra hábito e temperatura | a definir |
| 21 | A validação precisa incluir primavera e verão | Modelagem | Maior erro absoluto e maior capacidade nesse período | Validação só de inverno subestimaria o erro | a definir |
| 22 | Dar mais peso às horas caras no treino reduz o custo em euros | Modelagem | Estudos futuros (agora) | Liga a métrica de negócio ao treino | a definir |
| 23 | Refazer a previsão no intradiário e escolher modelo por custo-benefício compensa se o custo de computação crescer | Modelagem | Estudos futuros (evolução de produto) | Visão de produto; ideia, não aplicável ao case | a definir |
| 24 | Os prosumidores residenciais moram em casas fora do aquecimento distrital | Físico/clientes | Pesquisa sobre a Estônia | Explicaria a sensibilidade à temperatura | a definir |
| 25 | A relação entre consumo e temperatura é não linear | Físico/clientes | Pesquisa: bomba de calor no frio extremo, lenha | Sugeriria faixas de temperatura no modelo | a definir |
| 26 | Parte dos segmentos “empresa” é condomínio residencial | Físico/clientes | Pesquisa: estatística oficial e subsídio de 2022 | Mudaria a leitura de empresa contra residência | a definir |
| 27 | Condados urbanos têm perfil diferente dos rurais | Físico/clientes | Pesquisa: diferenças entre cidade e campo | Condado como variável de perfil | a definir |

## Perguntas de negócio e evolução de produto

A métrica que mais impacta a distribuidora é financeira. Por isso, além do erro absoluto (MAE), o case vai traduzir o erro do modelo em euros, ponderando pelo preço de cada hora.

**Perguntas de negócio**

- **Quanto custa o erro em euros**, e em que horas ele se concentra.
- **Quando a carteira compra e quando vende**, hora a hora, e como isso mudou em um ano.
- **Quais segmentos rendem abaixo do esperado** para a radiação que receberam.
- **Sensibilidade ao preço:** mostrar a armadilha da correlação ingênua (o frio aumenta o consumo e o preço) e o que sobra depois de controlar pelo tempo.

**Estudos futuros e evolução de produto**

Hoje o custo de computação é desprezível perto do custo do erro: um modelo de árvores prevê um dia em segundos, e um erro numa hora cara custa centenas de euros. Às 11h ainda não se sabe quais horas serão caras, então concentrar precisão exige prever também o preço.

| Horizonte | Estudo |
| --- | --- |
| Agora | Medir o erro em euros |
| Agora | Treinar dando mais peso às horas historicamente caras |
| Evolução de produto | Refazer a previsão no intradiário, com tempo atualizado, só nas horas de maior risco |
| Evolução de produto | Escolher o modelo por custo-benefício (simples por padrão, caro quando o risco justifica), quando o custo de computação ou de IA deixar de ser desprezível |

## Fontes

- [Enefit — Predict Energy Behavior of Prosumers (Kaggle)](https://www.kaggle.com/competitions/predict-energy-behavior-of-prosumers)
- [Euroheat — aquecimento distrital na Estônia](https://archive.euroheat.org/?p=2558)
- [Utilitas — aquecimento distrital](https://utilitas.ee/en/district-heating-and-cooling/)
- [PowerPoor — perfil energético da Estônia](https://powerpoor.eu/sites/default/files/2022-07/estonia-country-profile-english.pdf)
- [Odyssee-Mure — perfil da Estônia](https://www.odyssee-mure.eu/publications/efficiency-trends-policies-profiles/estonia.html)
- [Odyssee-Mure — perfil de 2024 (PDF)](https://www.odyssee-mure.eu:443/publications/efficiency-trends-policies-profiles/estonia-country-profile-english.pdf)
- [INFORSE — Sustainable Energy Vision for Estonia](https://www.inforse.org/europe/pdfs/Estonia-note.pdf)
- [IEA — EUR 8 milhões para eficiência de casas pequenas](https://www.iea.org/policies/15108-eur-8-million-for-small-houses-energy-efficiency)
- [IEA — revisão da política energética da Estônia](https://www.iea.org/news/new-iea-policy-review-offers-recommendations-for-estonias-energy-transition)
- [ERR — isenção fiscal para pequenos produtores](https://news.err.ee/1608828487/research-education)
- [ERR — Foresight Center sobre domicílios produtores](https://news.err.ee/1609240560/domestic-electricity-independence-in-estonia-rises-while-cost-benefit-falls)
- [ERR — frio e custos de energia em novembro](https://news.err.ee/1609851744/november-to-bring-colder-weather-and-higher-heating-related-power-costs)
- [ERR — recorde nacional de consumo](https://news.err.ee/1609211773/estonia-sets-new-national-record-for-electricity-consumptio)
- [Statistics Estonia — questionário de preço de eletricidade](https://stat.ee/sites/default/files/kysimustikud/2025/20409138525_Questionnaire_as_a_PDF_file_en.pdf)
- [EPOV — relatório sobre pobreza energética na Estônia](https://energy-poverty.ec.europa.eu/system/files/2024-05/epov_member_state_report_-_estonia.pdf)
- [EPAH — ficha da Estônia](https://energy-poverty.ec.europa.eu/sites/default/files/country_fiches/EPAH-Countryfiche_Estonia.pdf)
