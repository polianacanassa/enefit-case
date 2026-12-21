# Diário de bordo — case Enefit

Este diário conta o que aconteceu, base de dados por base de dados, com o que se tentou primeiro, o que mudou depois e o
que deu errado. Toda afirmação aponta para um arquivo do repositório. Os números não foram recalculados: vêm dos
resultados das hipóteses (`hipoteses/resultados/`), de `hipoteses/decisoes.md`, de `docs/` e dos relatórios de PR
(`agentes/registro/PR-NN/relatorio.md`).

**Sobre a cronologia.** O histórico de commits não estava acessível ao redator. A ordem abaixo vem das datas e das
referências dentro dos arquivos de registro (fase 0 de 17 a 19/12/2026; o restante, 20 e 21/12/2026, segundo
`agentes/registro/uso_ia_execucoes.csv`). Datas do CSV nem sempre coincidem com a dos commits: o verificador do PR-05
apontou uma linha datada de 20/12 que descreve correções de 21/12 (achado N6, `agentes/registro/PR-05/relatorio.md`).
Siglas: H = hipótese; F = hipótese da fase 0; "decisão N" = `hipoteses/decisoes.md`.

## Como o trabalho andou (visão geral)

1. **Fase 0 (17–19/12).** Pré-exploração fora do repositório (Claude.ai, Opus 5.5, esforço alto, com direção humana):
   varredura das sete bases, entendimento do mercado e lista de 27 hipóteses (F1–F27), sem nenhum teste
   (`docs/fase-0/como-foi-executada-fase-0.md`).
2. **Pesquisador independente.** Propôs 12 hipóteses (H01–H12) sem ler a fase 0 (`agentes/processo.md`, fluxo de uma
   hipótese).
3. **Conciliação e portão da hipótese.** As duas listas foram comparadas; o humano aprovou 26 hipóteses, reescreveu a H01,
   acrescentou H13–H26 a partir da fase 0 e definiu níveis A, B e C (`hipoteses/conciliacao.md`).
4. **Ferramentas do processo (PR-01)**, que no registro de uso de IA vêm antes da exploração do nível A: download,
   auditor e registro de uso de IA.
5. **Nível A** (9 hipóteses) e as decisões do portão (`hipoteses/decisoes.md`, decisões 1 a 6; PR #4 do GitHub). Uma
   hipótese nova (H27) nasceu de uma dúvida que o resultado da H02 deixou aberta.
6. **Tratamento de preços, nível B** (H03, H04, H11, H12, H22, H24), **tratamento das bases (PR-02)** e **nível C**
   reduzido a H08, H15 e H20 (decisão 13).
7. **Validação temporal e linha de base (PR-03)**, **job e painel em Docker (PR-06)**, **análises de negócio (PR-05)**.
8. **Modelo (PR-04).** No `main`. Ver a última seção.

---

## 1. `train.csv` (o alvo)

**O que tem.** 2.018.352 linhas, 69 segmentos, de 01/09/2021 a 31/05/2023; consumo e produção por condado, tipo de
cliente (`is_business`), `product_type` e hora (`docs/fase-0/fase-0.md`; `docs/tratamento.md`, contagens).

**O que foi encontrado de estranho.**
- 528 alvos nulos, sempre às 03:00 dos quatro dias de troca de horário (126 em 31/10/2021, 134 em 27/03/2022, 136 em
  30/10/2022, 132 em 26/03/2023), inclusive no outono, quando a hora repetida deveria gerar duplicata e não lacuna
  (`hipoteses/resultados/H02-convencoes-tempo-precos-dst.md`, evidência 3).
- Produção maior que zero de madrugada (fase 0). Teste da H05: só 2 de 67 unidades (42 e 56, empresas de `product_type` 3)
  passam de 1% do meio-dia de junho (razões de 1,49% e 1,09%); a carteira tem em média 0,6 kWh à noite contra 15,3 kWh ao
  meio-dia (`hipoteses/resultados/H05-producao-noturna.md`).
- Segmentos que nascem no dia 1º de cada mês, outros que somem (26, 41, 44, 47) e 6 com buracos (fase 0).
- O consumo medido já vem líquido do que o cliente produz e usa na hora (H16, abaixo).

**Hipóteses testadas e veredito.**

| Hipótese | Veredito | Número que importa | Fonte |
|---|---|---|---|
| H14 unidade do alvo | CONFIRMADA | máx. horário por kW 0,655 (faixa 0,6–1,0); soma diária 5,00 (faixa 3–7); consumo anual por ponto residencial 8.468 kWh. Só exclui Wh e MWh, não prova kWh. | `resultados/H14-unidade-do-alvo.md` |
| H05 produção noturna | CONFIRMADA (2 de 67 unidades; efeito em carteira pequeno) | razão máxima 1,49% | `resultados/H05-producao-noturna.md` |
| H16 consumo líquido do autoconsumo | REFUTADA pela cláusula do gradiente, mas o efeito existe | consumo cai 56% nas casas e 39% nas empresas nas horas 10h–15h de dias claros contra nublados; razão alto/baixo de capacidade por ponto 1,15 nas casas (mínimo 1,3) | `resultados/H16-consumo-liquido-autoconsumo.md` |
| H18 aquecimento elétrico | CONFIRMADA, com R² no limite | −4,14% do consumo médio de inverno por °C (dias úteis), R² 0,512 | `resultados/H18-aquecimento-eletrico-inverno.md` |
| H24 consumo × temperatura não linear | CONFIRMADA pela letra; evidência frágil | modelo em faixas reduz o MAE em 14,23%, mas 13 dos 14 pontos vêm da escolha da base dos graus-dia; contra graus-dia de base 10 °C, +1,13% | `resultados/H24-consumo-temperatura-nao-linear.md` |
| H11 feriados da Estônia | CONFIRMADA | MAE nos 21 feriados cai 20,84%; MAE total melhora 2,17%; o ganho vem dos feriados em dia útil | `resultados/H11-feriados-estonia.md` |
| H20 posição líquida sazonal | INCONCLUSIVA | venda ao meio-dia em 96,8% dos dias de maio/2023 e compra à noite em 100%; mas a razão das horas de venda entre os dois maios é 1,29 (limite 2), e não há junho a agosto de 2023 | `resultados/H20-posicao-liquida-sazonal.md` |
| H22 modelos separados | INCONCLUSIVA | ganho médio 3,17%, só 2 de 4 janelas passam de 3%; B tem o dobro de árvores | `resultados/H22-modelos-separados.md` |
| H10 normalizar o alvo pela capacidade | REFUTADA | B literal: MAE de 2 a 6 vezes o de A (média −328,1%); a melhor variante (B_nw) empata (+1,4%) | `resultados/H10-normalizar-alvo-capacidade.md` |
| H07, H09, H19, H25, H26 (consumo) | **não testadas** | fora do escopo por prazo (decisão 13) | `hipoteses/decisoes.md` |

**Como foi tratado.**
- As 528 linhas nulas são descartadas, no treino e na avaliação (decisão 3, H02). O PR-02 grava `alvo` com 2.017.824
  linhas (`docs/tratamento.md`); o PR-03 tem leitura própria que descarta as 528 e rejeita qualquer nulo fora das 03h dos
  dias de troca (relatório do PR-03).
- Radiação prevista entra no modelo de consumo (decisão 4, H16); feriado e véspera entram (decisão 9, H11, `holidays` EE
  0.111); o alvo fica em nível, com `installed_capacity` e `eic_count` como atributos (decisão 5, H10). A H18 propõe a
  temperatura prevista como atributo central do consumo residencial, mas isso é "implicação proposta" do resultado: não
  virou decisão de portão, e o passo preditivo da H18 não foi rodado.
- **Linha de base (PR-03).** O mesmo horário uma semana antes (lag de 168 h) vence as 7 janelas contra o lag de 48 h. Os
  números de `resultados/baseline_metricas.json`, cada um com o seu campo e a sua base:
  - **MAE geral da linha de base: 69,97 kWh** (`metricas.lag168h.geral[0].mae_kwh` = 69,969), em J1–J7 e nas 1.362.340
    linhas com previsão do lag de 168 h. É o número que o painel mostra e o que a verificação do PR-06 conferiu, e a mesma
    base do erro em euros somado: **15.202.621 €** (`metricas.lag168h.geral[0].erro_eur_total`), ou 15.170.424 € sem a hora
    de 4.000 €/MWh (`erro_eur_total_sem_pico`).
  - **MAE fora da escolha do lag: 73,22 kWh** (`mae_kwh_avaliacao.lag168h`, janelas J5–J7), contra 92,78 do lag de 48 h
    (`mae_kwh_avaliacao.lag48h`). O lag foi escolhido em J1–J4 (67,62 contra 88,93, `mae_kwh_escolha`). O 69,97 inclui as
    janelas da escolha; por isso o PR-06 (verificação, achado 7) diz que a comparação com o modelo deveria usar só a avaliação.
  - **69,99 kWh contra 90,56 kWh** (`mae_kwh_nas_linhas_comuns`, 1.361.832 linhas comuns aos dois lags): serve só para
    comparar os dois lags entre si e não é o MAE da linha de base. Uma versão anterior deste diário o apresentava como
    "o MAE da linha de base"; foi corrigido.
  - Para vencer, o modelo deve ser comparado nas mesmas janelas e linhas: contra 73,22 kWh se a comparação for só em J5–J7,
    ou contra 69,97 kWh e 15.202.621 € se for em J1–J7.

**Evolução e o que se aprendeu.**
- A H16 foi **refutada** pela letra do critério, mas o efeito de dia claro é grande e foi aproveitado: o portão decidiu
  usar a radiação como atributo, sem usar a capacidade por ponto como modulador (decisão 4). O critério não foi alterado.
- A H10 teve uma sensibilidade (lags normalizados, B_n e B_nw) acrescentada **depois** da primeira leitura. O veredito
  seguiu a versão literal; a sensibilidade só mostra que a melhor variante empata com o nível.
- A H24 foi confirmada pela letra, mas o portão registrou que o ganho vem da base dos graus-dia e mandou validá-la fora da
  amostra no PR-04 (decisão 12); no PR-04 a comparação 10 °C contra 15 °C saiu inconclusiva e ainda dentro da amostra
  (`docs/modelo.md`). Antes do teste, a duração do dia foi acrescentada como controle porque temperatura e
  duração do dia andam juntas (decisão 6); os critérios ficaram como estavam.
- A H22 foi desenhada com capacidade desigual entre os modelos (600 contra 300 árvores) e por isso não separa o efeito da
  separação do efeito de capacidade: decisão adiada para o PR-04 (decisão 11), que usou modelo único e a deixou aberta
  (decisão 17).
- O explorador corrigiu duas vezes o próprio script **antes** de qualquer veredito: na H06 o corte de nuvens estava em
  porcentagem em vez de fração; na H20 as "horas completas" pela moda do número de unidades eliminavam meses inteiros
  (`resultados/H06-...md`, desvios; `resultados/H20-...md`, desvios).
- O pesquisador cobriu pouco o consumo (só H07, H09 e H11 têm o consumo como alvo principal), que é o alvo obrigatório.
  A fase 0, com direção humana, cobriu melhor (`hipoteses/conciliacao.md`, Observações; `agentes/evolucao-processo.md`).

---

## 2. `client.csv` (clientes e capacidade instalada)

**O que tem.** 41.919 linhas, uma por dia e segmento, com pontos de medição (EIC) e capacidade solar instalada em kW.
A capacidade passou de 70,7 para 148,2 MW e os EICs de 3.159 para 7.457 (`docs/fase-0/fase-0.md`; recalculado no PR-05,
`analises/negocio.md`, seção e).

**O que foi encontrado de estranho.**
- Começa no bloco 2 (os 2 primeiros dias do `train` não têm cliente) e em 58 casos o segmento aparece no `train` antes de
  aparecer no `client` (fase 0).
- A capacidade não só cresce: há 776 quedas diárias, a maior de −1.254 kW (fase 0). A H06 conta 767 entre dias consecutivos
  (28.024 kW), contra 104.435 kW de altas.
- O PR-05 achou uma divergência com a fase 0: a fase 0 cita 58 MW de capacidade residencial no fim do período e a conta
  dá 60,5 MW em 29/05/2023; o total de 148,2 MW bate (`analises/negocio.md`, seção e; relatório do PR-05).

**Hipótese testada.**
- **H06 degraus mensais de capacidade: INCONCLUSIVA.** A Parte B (as quedas seriam migração entre contratos) foi
  **refutada**: só 16,2% do volume das quedas tem contrapartida de alta no mesmo condado e data (limite 30%). A Parte A
  (o rendimento nos dias 1–2 do mês difere dos vizinhos) cumpre a letra do critério por margem de um mês: sem 2023-03
  (7 condado-dias, +185%), só 4 de 6 meses (67%) têm o mesmo sinal, abaixo de 70%. A diferença usando a capacidade do
  próprio dia quase não muda, então a foto defasada de D-2 explica pouco (`resultados/H06-capacidade-degraus-mensais.md`).
- H10 (alvo normalizado pela capacidade): ver `train.csv`. H25 (empresa ou condomínio): não testada.

**Como foi tratado.** O PR-02 só confere chave única (0 linhas afetadas) e a função `disponivel_para(D)` entrega a foto de
D-2 (`docs/tratamento.md`). `installed_capacity` e `eic_count` entram como atributos em nível (decisão 5).

**O que se aprendeu.** A série de capacidade não é contínua: a maior parte das quedas é saída de contrato ou correção, não
troca de um contrato por outro (o dado não diz o motivo), e o cadastro cresce bem mais do que cai. Essa leitura foi para a
análise de negócio (`analises/negocio.md`, seção e), com a ressalva de que a H06 como um todo foi inconclusiva.

---

## 3. `electricity_prices.csv` (preço do leilão do dia seguinte)

**O que tem.** 15.286 linhas de preço horário, de −10 a 4.000 €/MWh; 36 horas com preço zero ou negativo
(`docs/fase-0/fase-0.md`; `docs/tratamento.md`).

**O que foi encontrado de estranho.**
- As horas faltantes são as 02h dos dias de troca de primavera, enquanto no `train` o buraco fica às 03h (fase 0).
- O único valor de 4.000 €/MWh está em `forecast_date` 2022-08-17 **17:00**, e o regulador da Estônia o situa às 18h–19h
  locais: o rótulo está 1 h atrás, compatível com CET/CEST (`resultados/H02-...md`, evidência 1).

**Hipóteses testadas e veredito.**
- **H02: CONFIRMADA** (pico às 17:00; preços e previsão perdem uma hora na primavera, mas em horas diferentes, 02h contra
  03h).
- **H27: CONFIRMADA.** Teste de estrutura de calendário: somar 1 h ao `forecast_date` é o único deslocamento que leva as
  horas ausentes dos preços (02h) para as da previsão e do alvo (03h), 2 de 2 (`resultados/H27-alinhamento-hora-precos.md`).
- **H15: CONFIRMADA.** Só 2 horas passam de 1.000 €/MWh (1.000,07 em 07/12/2021, 07:00 CET; 4.000 em 17/08/2022, 17:00
  CET), ambas em dias de preço médio 2 vezes a mediana móvel ou mais (3,29 e 2,64); picos ficam no dado. Há 36 horas de
  preço zero ou negativo (29 negativas, 7 zero) (`resultados/H15-picos-de-preco-reais.md`).
- **H08: REFUTADA** na janela fev–mai/2023: as 10% horas mais caras respondem por 15,7% a 17,2% do custo proxy (limite
  20%) e a ordem dos modelos é a mesma por MAE e por custo. A razão preço das horas caras/mediana é 3,36 na série inteira,
  2,79 na crise de ago–nov/2022 e **1,95** na janela de teste: o veredito vale para um período calmo
  (`resultados/H08-custo-desbalanco-ponderado.md`).
- **Não testadas:** H07 (clientes spot respondem ao preço), H19 (a correlação preço×consumo é o frio), H21 (previsibilidade
  do preço de D) e H23 (peso das horas caras no treino, que dependia de a H08 confirmar).

**Como foi tratado.**
- Decisão 3 (nível A): o resultado da H02 **implicava** somar 1 h, mas a decisão **não mandou aplicar**: o perfil horário
  médio do preço correlacionava mais com o do consumo sem deslocamento (0,930 contra 0,889) e o marco principal era um
  único evento. Em vez de decidir sobre esse indício, escreveu-se a H27, e a decisão 3 foi atualizada com o resultado:
  somar 1 h ao `forecast_date`, o ano todo (`hipoteses/decisoes.md`, decisão 3 e "Atualização — H27").
- Implementação em `src/enefit/tratamento_precos.py` (`docs/tratamento-precos.md`), feita pela sessão principal. **O
  registro mostra que verificador, QA e auditor "ainda não" tinham rodado nessa implementação
  (`uso_ia_execucoes.csv`, frente `tratamento-precos-hora-local`) e não há pasta de PR própria para ela**; o código foi
  depois reaproveitado e exercitado dentro do PR-02, que desloca as 15.286 linhas (`docs/tratamento.md`).
- Decisão 14 (H15): os picos ficam no dado e o custo em euros é sempre reportado com e sem a hora de 4.000 €/MWh
  (`erro_eur_total` e `erro_eur_total_sem_pico`, implementado no PR-03). O preço de D entra só na avaliação, nunca como
  atributo (`resultados/FORMATO.md`).
- No PR-03: 2.990 linhas de 31/05/2023 ficam sem preço; nas 29 horas de preço negativo o erro em euros sai negativo (custo
  líquido, 0,009% do total).

**O que se aprendeu.**
- A hora de pico só aparece corretamente depois de trocar de relógio; vale conferir o relógio de cada base antes de
  juntar.
- A H15 teve uma contagem errada: o texto original dizia 32 horas de preço zero ou negativo em abril e maio de 2023; o
  correto é 33 (as 36 do total e as 3 de 31/12/2022 não mudam). O verificador do PR-05 refez a contagem, e a errata foi
  registrada na própria H15 (`resultados/H15-...md`, item preço zero ou negativo; `agentes/registro/PR-05/relatorio.md`).
  O texto original atribuía o erro a "um erro de soma", causa que o verificador diz não poder confirmar.
- No PR-05, a manchete sobre preço juntava dois períodos (razão 3,4 da série inteira com os 17% de fev–mai/2023) e sugeria
  que, mesmo com horas 3,4 vezes mais caras, elas pesavam só 17%. Foi corrigida depois do achado do verificador (achado 2,
  `agentes/registro/PR-05/verificacao.md`).

---

## 4. `gas_prices.csv` (preço do gás)

**O que tem.** 637 linhas, preço diário (mínimo e máximo), completo e sem anomalias; mostra a crise de 2022 (fase 0).

**O que foi encontrado de estranho.** Nada.

**Hipóteses.** Nenhuma testou o gás diretamente. A H15 o usou só como contexto: no dia do pico de 17/08/2022 o gás estava
24% acima da média dos 7 dias anteriores (242,5 contra 195,8), mas em dezembro de 2021 estava estável (88,0 contra 87,5),
"o gás não explica o pico em si" (`resultados/H15-picos-de-preco-reais.md`).

**Como foi tratado.** O PR-02 só confere chave única e `origin_date` = `forecast_date` − 1 dia, sem linhas afetadas; para a
disponibilidade, "D-1" foi lido como o preço do dia D-1 publicado em D-2, **leitura não conferida com a publicação real**
(`docs/tratamento.md`, "Pendências para o portão", item 3).

**O que se aprendeu.** Até aqui, o gás é a base com menos história: não gerou hipótese própria nem atributo decidido no
registro. No PR-04 ele **não entrou** como atributo: nem o preço do gás nem o preço do mercado do dia seguinte são
atributos do modelo, e o preço da eletricidade só entra no erro em euros (`docs/modelo.md`, seção 2).

---

## 5. `historical_weather.csv` (tempo medido)

**O que tem.** 1.710.802 linhas, 112 pontos por hora, sem buracos; unidades diferentes das da previsão (nuvens em %, neve
em cm) (fase 0).

**O que foi encontrado de estranho.**
- A fase 0 mediu a correlação entre radiação e produção por deslocamento e achou o máximo **sem** deslocamento (0,877 no
  medido), o que contradizia a suspeita de fuso e deixou o assunto em aberto (fase 0, varredura).
- 4 linhas duplicadas no CSV bruto (2022-11-12 15:00, `data_block_id` 439), com valores diferentes (radiação de 526 contra
  0 na mesma estação e hora): descartadas por inteiro, sem critério melhor (`docs/tratamento.md`).
- Sem estrutura de horário de verão: 24 timestamps nos dias de troca, sem lacuna nem duplicata (H27, observação).

**Hipóteses testadas e veredito.**
- **H01: CONFIRMADA, só para o medido no inverno.** No inverno o alvo casa melhor com a radiação medida de uma hora à
  frente nos dois anos (correlação 0,704 contra 0,643 em 2021–22; 0,614 contra 0,562 em 2022–23). No verão o melhor é zero,
  e a previsão não tem deslocamento em nenhuma estação (`resultados/H01-fuso-horario-clima.md`).
- **H12: REFUTADA** (viés da previsão de radiação de +4,28% nos pontos mapeados, e a correção piora o MAE de produção em
  0,85%). A parte 1 serviu de verificação independente da conversão de fuso: antes da conversão a correlação previsão ×
  observado no inverno é máxima com +1 h (0,983 contra 0,898); depois, em zero (0,983) (`resultados/H12-...md`).
- **H04: CONFIRMADA** (neve; ver `forecast_weather.csv`).
- **H13**: o histórico não tem nenhuma radiação negativa; só a previsão tem.

**Como foi tratado.**
- Decisão 1 (nível A), com quatro opções: o histórico é tratado como fuso fixo UTC+3 e convertido para a hora local
  (Europe/Tallinn), subtraindo 1 h só no horário padrão (opção B). 790.274 linhas deslocadas (46,2%), 448 linhas de hora
  repetida do outono mantidas e sinalizadas, 4 duplicatas do CSV descartadas (`docs/tratamento.md`).
- A causa (fuso fixo) é **inferida, não confirmada**; o impacto no erro do modelo foi medido no PR-04 e saiu contra a
  expectativa (decisão 16; ver "Resultado do modelo", no fim).

**O que se aprendeu, e o erro que o processo pegou.**
- A H01 foi **reescrita no portão**: o critério original só confirmava se a defasagem ótima fosse diferente de zero, mas a
  fase 0 já tinha a correlação máxima sem deslocamento. Virou teste de confirmação por quatro células (previsão/medido ×
  inverno/verão) e a observação da fase 0 só definiu a margem de desempate de 0,01 (`hipoteses/conciliacao.md`).
- **Vazamento temporal achado pelo verificador no PR-02.** A primeira versão cortava o histórico pela hora local já
  convertida (≤ D-1 10:00), mas a disponibilidade do arquivo é definida pelo rótulo bruto (`data_block_id`). Em horário
  padrão, a hora local é o rótulo menos 1 h, então 112 linhas (uma hora por estação) que só chegam no bloco de D+1 entravam
  em 294 dos 637 dias, e a neve herdava o erro. O PR foi **reprovado** nessa verificação (commit fe0bd18); a revisão 1
  passou a cortar pelo rótulo (09h local no inverno), e a checagem contra o `data_block_id` não achou divergência em 636
  dias. Também se mostrou que os testes detectam o erro antigo: com o corte errado, 14 testes falham
  (`agentes/registro/PR-02/relatorio.md`; `docs/tratamento.md`).
- A contagem "294 dias" também foi revista: a medição direta sobre as 637 rodadas deu 292 dias de horário padrão (mais 2 da
  primavera e 2 do outono), e é o número válido (`docs/tratamento.md`, nota; R4b-1 ainda aberto como baixa).
- **Decisão revertida.** A primeira versão do PR-02 descartava as duas cópias da hora repetida do outono (448 linhas do
  histórico e 896 da previsão) sem decisão do portão que mandasse; a decisão 1 escolheu a regra B justamente por "não
  descartar nenhum registro". A revisão 1 passou a mantê-las, sinalizadas com `hora_repetida` e `ocorrencia`.
  Consequência para o PR-04: nos lags de 48 h e 168 h, 264 linhas do alvo ficam sem par (com o filtro) ou duplicadas
  (sem ele).

---

## 6. `forecast_weather.csv` (previsão do tempo)

**O que tem.** 3.424.512 linhas (781 MB), 637 blocos de 5.376 linhas, sem buracos; única fonte do tempo do dia D.

**O que foi encontrado de estranho.**
- A rodada aparece às 01h no inverno e às 02h no verão, o que bate com a Europa Central; por isso o dia D cai em
  `hours_ahead` **22–45 no verão e 23–46 no horário padrão**. A regra fixa 22–45 do `CLAUDE.md` só está certa em 341 dos
  637 dias; erra em 292 dias de horário padrão (traz a hora 22 e perde a 46), em 2 de primavera e 2 de outono
  (`docs/tratamento.md`, "Outros achados nos dados").
- 448 chaves duplicadas por causa da troca de horário; em 31 mil linhas a hora prevista não é a rodada mais `hours_ahead`.
- Radiação levemente negativa (41.682 em `surface_solar_radiation_downwards`, 61.559 em `direct_solar_radiation`, até
  0,77 Wh/m²) e 2 radiações nulas em 2022-08-11, fora da janela de 22–45 h.
- `snowfall` e `total_precipitation` previstas também trazem ruído negativo (36.466 e 79.808 valores) — achado só no QA do
  PR-02, não na exploração (decisão 15).

**Hipóteses testadas e veredito.**
- **H13: REFUTADA** pela cláusula de vizinhança (6.986 negativos de radiação direta com vizinho acima de 50 Wh/m², 83%
  em borda de nascer e pôr do sol); magnitude sempre abaixo de 1 Wh/m² e truncar muda a correlação em 0,000000
  (`resultados/H13-radiacao-negativa.md`).
- **H04: CONFIRMADA.** Com neve acumulada, 9,7% das unidades-dia tiveram produção zero ao meio-dia contra 1,6% sem neve;
  razão poolada por decil de radiação prevista 3,97 (critério 3). O atributo reduz o MAE de produção de dez a fev em 5,39%
  (critério 5%), **frágil**: janeiro quase não muda (+0,31%) e fevereiro puxa o agregado (`resultados/H04-neve-paineis.md`).
- **H03: REFUTADA** (ver mapeamento, seção 7).
- **H12: REFUTADA** (seção 5).
- **H01** (a previsão não tem deslocamento de hora em nenhuma estação) e **H16** (decisão 4: a radiação prevista entra
  no modelo de consumo). A temperatura prevista é proposta pela H18 e pela H24, sem decisão de portão sobre ela.

**Como foi tratado.**
- Decisão 2: a radiação prevista negativa é truncada em zero, **apesar da refutação da H13**. O critério não foi alterado:
  a truncagem é decisão de tratamento sustentada pela magnitude desprezível, não confirmação da hipótese.
- Decisão 15: `snowfall` e `total_precipitation` previstos também truncados em zero, antes da média por condado. Origem:
  o QA do PR-02 deixou **de propósito um teste vermelho** (`test_neve_acumulada_nao_e_negativa`: 180 condado-dias com neve
  acumulada entre −0,0019 e 0 cm) em vez de afrouxá-lo com tolerância. O portão escolheu truncar; o teste ficou verde sem
  ser alterado. A evidência virou teste reproduzível. `com_neve` não muda em nenhum dos 10.192 condado-dias; que a H04 não
  seja afetada é **inferência**; o PR-04 devia confirmá-la rodando o modelo com e sem a truncagem, mas essa conta foi
  **dispensada por prazo** (decisão 17) e a inferência segue sem medida (`hipoteses/decisoes.md`, decisão 15;
  `docs/tratamento.md`).
- Neve acumulada (decisão 10): 49,4% dos condado-dias de nov–mar com 1 cm ou mais (a H04 registra 49%). O PR-02 corta o
  observado no rótulo (09h local no inverno), enquanto o script da H04 usava 10h local.
- Previsão no PR-02: 896 linhas de hora repetida mantidas e sinalizadas; só a rodada de D-1 é devolvida por
  `disponivel_para(D)`, selecionada pela data de `forecast_datetime`, que bate 100% com o `data_block_id`.

**O que se aprendeu.**
- A regra de relógio do `CLAUDE.md` é uma boa primeira aproximação, mas a medição por `data_block_id` mostrou três pontos
  em que a letra da tabela e o dado divergem (histórico, `hours_ahead`, preço e gás). O PR-02 seguiu o dado e **deixou a
  atualização do `CLAUDE.md` para o portão**; ela continua pendente (`docs/tratamento.md`, "Pendências para o portão").
- A H04 e a decisão 15 deixaram uma conta para o PR-04, rodar o modelo de inverno com e sem a truncagem, que não foi feita.

---

## 7. `weather_station_to_county_mapping.csv` (estação → condado)

**O que tem.** Mapeia os 112 pontos de grade do clima a condados. Só 49 têm condado (15 condados); os demais caem no mar,
na Letônia ou na Rússia. O condado 12 não tem nenhuma estação (fase 0; H01, desvios).

**O que foi encontrado de estranho.** As coordenadas têm ruído de ponto flutuante (58,49999999). Sem arredondar a 0,1° nos
dois lados da junção, só 13 das 49 estações casam; arredondando, casam as 49 (`docs/tratamento.md`).

**Hipótese testada.** **H03 cobertura espacial do clima: REFUTADA.** Média ponderada por vizinhos (B): −1,07% no agregado;
B mais média nacional (C): +2,24%, abaixo do limite de 3% e dentro do ruído entre sementes (1% a 2%). O resultado é
instável (de −0,02% a +3,58% por mês) (`resultados/H03-cobertura-espacial-clima.md`).

**Como foi tratado.** Decisão 7: **sem vizinhos e sem média nacional**; o clima por ponto segue o mapeamento por condado.
O condado 12 recebe a média nacional das 112 estações (marcada em `media_nacional`) porque não tem outro clima. **O
verificador do PR-02 apontou que isso é uma leitura**: a decisão diz "sem média nacional", e o PR a entendeu como recusa
da média nacional como atributo adicional (versão C). A fonte da regra do condado 12 é o desenho da própria H03 e a H04.
A confirmação cabe ao portão (`docs/tratamento.md`, pendência 4; relatório do PR-02, achados R2-3 e 5).
Saída: `historico_condado` (244.400 linhas, 16 condados) e `previsao_condado` (489.216).

**O que se aprendeu.** Uma média mais ampla ajuda pouco (+2,24%) e talvez só por suavizar ruído (efeito de ensemble); o
teste não separa as duas causas. Com 3 janelas, 2,24% está na faixa do ruído.

---

## Hipóteses que não foram testadas

Oito das 27: H07, H09, H17, H19, H21, H23, H25 e H26. A decisão 13 diz que ficaram de fora "por prazo, não por falta de
mérito" e vão para estudos futuros. H17 foi liberada pela confirmação da H04 e também ficou fora (decisão 10); H23 só
rodaria com a H08 confirmada, e a H08 foi refutada; H07 dependia da H19. A fase 0 já avisava que F11, F24 e F26 provavelmente
não eram respondíveis com os dados (`hipoteses/conciliacao.md`).

---

## O que deu errado e foi corrigido (por julgamento humano ou por uma etapa do processo)

| Quando e onde | O que deu errado | Quem pegou e o que mudou | Fonte |
|---|---|---|---|
| H01 (portão da hipótese) | Critério escrito sem saber que a fase 0 já tinha achado correlação máxima sem deslocamento. | Conciliação apontou a tensão; o humano reescreveu a H01 como teste de confirmação por célula. | `hipoteses/conciliacao.md` |
| Pesquisador | Poucas hipóteses sobre consumo, o alvo obrigatório. | Registrado, **não corrigido por prazo**; a fase 0, com direção humana, cobriu o tema. | `agentes/evolucao-processo.md` |
| H06 e H20 (explorador) | Corte de nuvens em % em vez de fração; exclusão de meses inteiros por uma regra de "horas completas". | O próprio explorador corrigiu antes de qualquer veredito; o critério não foi alterado. | resultados H06 e H20, "Desvios do desenho" |
| H10 | A leitura literal do desenho prejudicava B (a árvore não divide o lag pelo denominador). | Sensibilidade acrescentada depois e rotulada como tal; o veredito seguiu a versão literal. | `resultados/H10-...md` |
| H24 | Temperatura e duração do dia andam juntas. | Controle acrescentado ao desenho antes de rodar; critérios intactos. Depois, a sensibilidade mostrou que o ganho vinha da base dos graus-dia. | decisões 6 e 12 |
| Decisão 3 (H02) | O deslocamento de 1 h dos preços tinha indício contrário (perfil horário). | Não foi aplicado; criou-se a H27, que resolveu pela estrutura do calendário. | decisão 3 e H27 |
| PR-01 | **7 rodadas de verificação, 6 revisões.** A revisão 6 (exceção no portão: só testes reexecutados) foi seguida de uma rodada que achou 3 problemas médios, incluindo relatório com "APROVADO" enquanto o HEAD reprovava. | O processo mudou: só achado crítico ou alto devolve o PR, a partir do PR-02. | `agentes/registro/PR-01/relatorio.md`; `agentes/evolucao-processo.md` |
| PR-02, verificação 1 | **Vazamento temporal de 1 h** no histórico (112 linhas em 294 dias) e hora repetida do outono descartada sem decisão. | Verificação **reprovou**; revisão 1 corrigiu os dois. | `agentes/registro/PR-02/relatorio.md` |
| PR-02, QA | Teste vermelho de propósito (neve acumulada negativa) que nenhuma decisão cobria. | Decisão 15 (truncar). | decisão 15 |
| PR-02, auditoria | Commit 99ae8d3 alterou texto e teste **depois** da verificação e do QA: o auditor reprovou por ordem. | Revisão 4: merge da `main` (PR-03) **com resolução de conflitos**, renumeração da decisão (14 para 15, porque a main já tinha uma 14), e achados R4-1 a R4-7; entre eles um assert do QA que ficara apontando para a decisão 14 e passava pelo motivo errado. | relatório do PR-02; CSV |
| PR-03 | A decisão 14 foi registrada em `decisoes.md` pela sessão principal, sem agente de hipótese e sem linha de uso de IA; o auditor reprovou por ordem. O verificador não conseguiu confirmar quem aprovou a decisão. | Relatório refeito, linha de IA adicionada, "confirmar no portão" registrado. | relatório do PR-03, achados 6 e 7 |
| PR-03 | As revisões 1 a 3 vieram de verificações "aprovado com ressalvas", não de reprovação, embora o processo só preveja volta por reprovação. | Registrado como decisão do processo. | relatório do PR-03, achado 7 |
| PR-05, verificação | 5 achados médios de afirmações sem evidência (frase sobre "erro da produção pesa mais no verão" que a H20 diz explicitamente **não** ter medido; "o teste confirmou" a parte das saídas quando a H06 **refutou**; manchete do preço junta dois períodos; "em grande parte, aquecimento" sem respaldo); e mutações mostraram que os testes não ligavam o texto aos resultados. | Correções em duas rodadas; N1 a N4 novos achados baixos corrigidos; o achado 5 ficou parcial. | `agentes/registro/PR-05/verificacao.md` |
| PR-05, auditoria | A verificação da correção não vinha depois do último código: o auditor reprovou por ordem. | A ordem foi refeita: reverificação do b85ad0c e repetição do QA, depois do código. | relatório do PR-05 |
| H15, PR-05 | Contagem de 32 em vez de 33 horas de preço zero ou negativo em abril–maio de 2023. | Corrigida na revisão do PR-05, errata na própria H15. | `resultados/H15-...md` |
| PR-06, verificação | **Alto:** o contrato do modelo no job não cortava o treino em D-2 (vazamento do dia previsto). | Corrigido na revisão 1 (o job calcula `ate` = D-2; sem `DIA_D` o modelo não roda), com teste de regressão por achado. | relatório do PR-06 |
| PR-06, verificação | O verificador **apagou um volume Docker** (`enefit-case_dados`) que julgou ser sobra. | Incidente registrado; proposta de proibir comandos que apagam no prompt do verificador, **ainda pendente**. | `agentes/evolucao-processo.md` |
| PR-06 | Docker do zero não foi verificado no ambiente dos agentes (sem daemon e `apt` bloqueado); `DIA_D` aceita formatos ambíguos (5 xfail estritos). | O Docker do zero foi testado em 20/12 pela responsável, no Codespaces (job terminou, painel abriu na 8501, linha de base: MAE 69,97 kWh, 15.202.621 €, 1.362.340 linhas), fora da sessão de agentes; o `DIA_D` segue como pendência do portão. | relatório do PR-06, itens C e D; `agentes/registro/final/teste-docker.md` |
| PR-06, auditoria | Sessão principal sem linha de uso de IA. | Hoje o CSV tem uma linha da sessão principal na frente PR-06. | relatório do PR-06, item F; CSV |
| Uso de IA, todo o projeto | Os tokens dos subagentes provavelmente não entram no contador; quase tudo é estimado. | Registrado; fonte de medição ainda por definir. | `agentes/evolucao-processo.md` |

## O processo aprendeu

O processo foi mudando enquanto rodava. As sete melhorias propostas depois do PR-01 (a primeira, aplicada a partir do
PR-02), o incidente do volume Docker, as pendências do auditor e a nota sobre medição de uso de IA estão em
`agentes/evolucao-processo.md` e resumidas no [README](README.md#evolução-do-processo). Um padrão se repete: **a ordem das
etapas** (código, verificação, QA, auditoria) foi a causa de reprovação automática no PR-02, no PR-03 e no PR-05, sempre
porque algo mudou depois da etapa que deveria vir depois dele.

## Resultado do modelo

Fonte: `docs/modelo.md`, `resultados/modelo_metricas.json` e `hipoteses/decisoes.md` (decisões 16 e 17). O modelo é um
LightGBM único, com `is_consumption` como atributo, comparado com a linha de base de lag 168 h nas mesmas 7 janelas.

**O que se tentou e o que saiu.** A linha de base ficou em 69,97 kWh de MAE e 15,20 milhões de euros de erro somado nas
janelas. O modelo, nas mesmas 1.362.340 linhas, chegou a 49,28 kWh (**−29,6%**) e 10,92 milhões de euros (**−28,2%**;
15.202.621 € contra 10.920.833 €). O erro em euros usa o preço do mercado do dia seguinte, não o de desbalanço, que não
está nos dados: serve para comparar, não como valor absoluto.

| Janela | MAE base (kWh) | MAE modelo (kWh) |
|---|---:|---:|
| J1 | 75,46 | 58,54 |
| J2 | 80,65 | 55,09 |
| J3 | 65,77 | 44,03 |
| J4 | 48,96 | 36,21 |
| J5 | 45,66 | 33,49 |
| J6 | 69,13 | 46,96 |
| J7 | 105,71 | 71,51 |

O modelo vence nas 7 janelas, nas quatro estações e nas duas séries (produção 62,50 → 37,90; consumo 77,44 → 60,67). A J1
treina só com o inverno e prevê a primavera, e ainda assim vence.

**Fora da escolha do lag.** O 69,97 inclui J1–J4, que serviram para escolher o lag; só em J5–J7 a base é 73,22 kWh
(`baseline_metricas.json`, `mae_kwh_avaliacao`). O `modelo_metricas.json` não traz um MAE do modelo agregado só em J5–J7
(só por janela), então ele não é citado aqui. Em cada uma de J5, J6 e J7 o modelo vence a base (tabela).

**O que se aprendeu.** 95,8% do ganho vêm dos lags e médias do alvo (`media_7d_mesma_hora` 62%, `lag_168h` 20%); clima
previsto e graus-dia somam 1,5%, clima medido 0,2%, feriado 0,12% e neve 0,1%. O trabalho pesado é a modelagem em nível com
lags; o que o clima faz em dias específicos (frio, feriado) não foi medido.

**H01, conclusão corrigida (decisão 16).** A evidência da H01 era a correlação do clima medido da mesma hora com a
produção, e a decisão 1 adotou a correção. Medido no modelo, no inverno (a única estação em que a correção muda as
horas) ela **piora** o MAE em 0,275 kWh (33,372 contra 33,097; IC95% +0,09 a +0,45, sem incluir zero). No total é
**inconclusivo**: +0,11 kWh (IC −0,03 a +0,25) e 0,03% em euros. O portão **manteve a correção por prazo**, sem reverter a
decisão 1. Ressalvas: uma só semente por variante, os `hist_*` respondem por só 0,2% do ganho, e a explicação de por que a
correção não ajuda é hipótese não testada. A revisão (várias sementes, hora de cada `hist_*`) ficou nas pendências de
`agentes/evolucao-processo.md`. A conclusão acima é a corrigida registrada na decisão 16; este diário não reconstrói
como a primeira redação do relatório a descrevia.

**Limitações do relatório do PR-04** (`docs/modelo.md`, seção 6):
- Decisão 15 dispensada por prazo: a truncagem de neve e precipitação não foi medida no modelo (efeito inferido como
  desprezível, 0,1% do ganho).
- Decisão 11 (H22, modelo único contra separados) continua aberta.
- Base de graus-dia 10 °C contra 15 °C: inconclusiva (49,60 contra 49,18 kWh, menos que o ruído de semente de 0,72) e
  dentro da amostra (fev–mai/2023 cai em J6–J7).
- Uma só semente; hiperparâmetros fixos além da perda e do número de árvores; 180 segmentos-dia de segmentos novos sem
  previsão em 49 dias.
- Achados baixos pendentes: hora repetida do outono descartada nas duas ocorrências (comentário e filtro divergem); o teste
  com dados reais só envenena o alvo; os testes de aceite leem o JSON; `prever` usa estado global e não valida `D`
  (resolver no PR-06).

**Mantido pendente.** A seção g de `analises/negocio.md` (erro em euros por hora do dia) e a comparação do modelo com a
linha de base no painel.
