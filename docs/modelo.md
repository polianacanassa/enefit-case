# Modelo de consumo e produção (PR-04)

Um LightGBM único prevê, hora a hora, o consumo e a produção de cada segmento (`county`, `is_business`,
`product_type`) para o dia D, com `is_consumption` como atributo (decisão 11: modelos separados ficam para a H22).
Ele é comparado com a linha de base do PR-03 (lag de 168 h) nas mesmas janelas, em kWh e em euros.

Resumo: **o modelo supera a linha de base em MAE em todas as janelas, nas duas séries e nas quatro estações do ano**
(49,28 contra 69,97 kWh, −29,6%) e reduz o erro em euros em 28,2%. Sobre a correção de fuso do histórico (H01): **no inverno,
a única estação em que ela muda as horas, ela piora o MAE em 0,275 kWh (intervalo de 95% de +0,09 a +0,45, que não inclui
zero); no total, o resultado é inconclusivo**. A correção fica mantida por prazo; detalhes na seção 5.

## 1. Como rodar

```bash
pip install -r requirements.txt
PYTHONPATH=src python -m dados.pipeline --entrada data/extraido --saida data/processado      # PR-02
PYTHONPATH=src python -m validacao.executar --dados data/processado --saida resultados       # linha de base (PR-03)
PYTHONPATH=src python -m modelo.escolher --saida resultados/modelo_escolha.json              # perda e nº de árvores (≈1,5 min)
PYTHONPATH=src python -m modelo.avaliar --dados data/processado --saida resultados           # ≈14 min em 4 núcleos
PYTHONPATH=src python -m modelo.avaliar --importancia                                        # ≈40 s
```

Saídas: `resultados/previsoes_modelo.parquet` (fora do Git, no formato de `resultados/FORMATO.md`),
`resultados/modelo_metricas.json`, `resultados/modelo_escolha.json` e `resultados/modelo_importancia.json`
(agregados, versionados). A `validacao.executar` agora lê a saída de `src/dados/` (e não mais o CSV bruto); a linha de
base gerada assim é idêntica à do PR-03 (`baseline_metricas.json` igual, testado).

Uso como biblioteca (contrato do PR-06):

```python
from modelo.modelo import treinar, prever
treinar("data/processado", ate="2022-11-13")   # ate = D-2 do dia a prever; o alvo posterior é descartado
prever("2022-11-15")                            # formato de previsoes_baseline.parquet
```

`treinar(dados_dir, ate)` exige `ate` (não existe "treinar com tudo") e descarta o alvo de `ate`+1 em diante antes de
montar qualquer atributo. `prever(D)` recusa um modelo com `ate` > D-2 (`ValueError`) e recorta as bases com
`dados.disponibilidade.disponivel_para` antes de montar os atributos. A grade é a foto de clientes de D-2 (segmentos × consumo e produção × horas de D). O `real_kwh`, o `erro_kwh` e o erro em euros vêm
preenchidos quando o alvo de D existe nas bases (avaliação). Sem o alvo de D (produção), `real_kwh` e `erro_kwh` ficam nulos,
juntos, e `validacao.formato.validar_formato` aceita nulos só nesses dois campos e só nessa situação (`previsto_kwh` nunca é nulo).

## 2. Atributos e o relógio dos dados

| Grupo | Atributos | Por que cabe às 11h de D-1 |
|---|---|---|
| Alvo defasado | `lag_48h`, `lag_72h`, `lag_96h`, `lag_120h`, `lag_144h`, `lag_168h`, `lag_192h`, `lag_336h`, `media_7d_mesma_hora` (D-2 a D-8), `media_dia_d2`, `lag_48h_outro_tipo` (produção para o consumo e vice-versa) | todo lag é ≥ 48 h (o alvo vai até D-2); o construtor recusa lag menor |
| Capacidade (H10) | `installed_capacity`, `eic_count` | última foto do `client.csv` com data ≤ D-2; o alvo fica em nível, sem normalizar |
| Clima previsto de D (H16) | temperatura, ponto de orvalho, nuvens (4), radiação direta e global, neve, precipitação, vento, mínima e média do dia, radiação do dia | só a rodada de D-1, linhas com `forecast_datetime` em D; radiação entra também no consumo |
| Clima medido | `hist_temperature_lag48h`, `hist_shortwave_radiation_lag48h`, `hist_cloudcover_total_lag48h`, `hist_temp_media_d2` | histórico na hora t-48 h (dia D-2 inteiro, que já chegou); é onde a H01 atua |
| Graus-dia (H24) | `graus_hora_prev`, `graus_dia_prev`, `graus_dia_d2_medido`, base 15 °C | derivados da temperatura prevista de D e medida em D-2 |
| Calendário (H11) | `feriado`, `vespera_feriado`, `fim_de_semana`, `dia_semana`, `mes`, `hora` | calendário oficial |
| Neve (H04) | `neve_acumulada_cm`, `com_neve` | já calculados só com histórico ≤ D-1 10h e a previsão (PR-02) |
| Sol | `elevacao_solar`, `duracao_dia_h` | astronomia; `duracao_dia_h` é o controle da H24 (decisão 6) |

O preço do mercado do dia seguinte **não é atributo**, nem o preço do gás: o preço só entra no erro em euros.

**Provas (tests/modelo/):**
- `test_atributos_nao_mudam_quando_o_futuro_muda` (sintético) e `test_atributos_reais_nao_mudam_quando_o_futuro_muda`
  (dados reais, cinco dias: verão, inverno, véspera de Natal e as duas trocas de horário): os atributos de D saem
  idênticos com as bases completas, com `disponivel_para(D, ...)` e com tudo o que veio depois do corte trocado por
  lixo (alvo de D-1 em diante, histórico depois do corte, rodadas de previsão de D em diante, fotos do cliente, neve).
- `test_o_teste_de_envenenamento_detecta_um_lag_de_24_horas`: o mesmo teste falha com um lag de 24 h, então ele detecta
  vazamento de fato.
- `test_o_treino_nunca_usa_alvo_posterior_ao_corte`: com `ate` = D-2 e o alvo posterior trocado por lixo, o modelo
  treinado é idêntico (texto do modelo igual), o último dia usado é `ate`; com o corte um dia depois o modelo muda
  (controle).
- `test_avaliacao_em_janelas_e_igual_a_treinar_e_prever_dia_a_dia`: o caminho em massa da avaliação (um treino por
  janela) dá a mesma previsão que `treinar(ate=D-2)` + `prever(D)`.
- `test_a_grade_e_a_foto_de_d_menos_2_e_so_deixa_de_fora_segmentos_novos` e `test_grade_so_tem_os_segmentos_da_foto_de_d_menos_2`:
  a grade de `prever(D)` é a foto de clientes de D-2 (não a união das fotos anteriores); só ficam sem previsão as linhas do alvo de
  segmentos que não estão nessa foto (segmentos novos).
- `test_prever_dia_sem_alvo_devolve_nulos_em_real_e_erro_e_o_formato_aceita` e `test_prever_dia_com_alvo_nao_tem_nulo_em_real_nem_erro`: os dois casos de `prever(D)`.

## 3. Treino e validação

- **Janelas:** as 7 janelas crescentes do PR-03 (abr/2022 a mai/2023). Para cada janela o modelo é treinado com o alvo até
  o D-2 do primeiro dia dela (de 644 mil a 1,82 milhão de linhas) e prevê todos os dias da janela. Os lags usam o alvo real
  já disponível (D-2 ou antes). O primeiro dia dos dados (2021-09-01) fica fora do treino porque não tem rodada de
  previsão de D-1.
- **Hiperparâmetros fora da avaliação:** a função de perda e o número de árvores foram escolhidos treinando até
  2022-01-29 e validando em fev–mar/2022, antes da primeira janela (`resultados/modelo_escolha.json`). No MAE da
  validação: L2 43,98 (800 árvores) e 44,11 (600), L1 44,40 e 44,59, Huber com `alpha` padrão muito pior (310); a linha de base
  de lag 168 h dá 53,12 nas mesmas linhas. Ficou L2 com 600 árvores (a curva é plana depois disso). Os demais parâmetros
  são fixos e não foram ajustados (`num_leaves` 63, taxa 0,05, `feature_fraction` e `bagging_fraction` 0,8).
- **Reprodutibilidade:** semente 42, `deterministic=True`, `force_row_wise=True`, 4 threads, LightGBM 4.7.0. Dois
  treinos iguais dão previsões idênticas (`test_numeros_reproduziveis_com_semente_fixa`); outra semente muda o resultado
  (seção 5).

## 4. Resultados contra a linha de base

Todas as comparações usam as **mesmas 1.362.340 linhas** que a linha de base cobre (o modelo prevê 5.200 linhas a mais,
as que a linha de base não tem). Erro em euros = |erro_kwh| × preço do dia seguinte da hora (€/MWh) ÷ 1000 (H14), com o
alinhamento de hora da H27; 2.990 linhas de 31/05/2023 não têm preço e ficam fora da soma em euros. O total em euros é
custo líquido (29 horas de preço negativo) e é reportado também sem a hora de 4.000 €/MWh (H15).

**Aproximação do preço:** o preço do mercado do dia seguinte é só uma aproximação do custo do erro. O que a empresa paga é o
preço de desbalanço, que não está nos dados. Os euros abaixo medem o erro ponderado pelo preço da hora, não a conta real
de desbalanço; vale para comparar o modelo com a linha de base, não como valor absoluto.

### Geral

| | MAE (kWh) | Erro médio (€/linha) | Erro total (€) | Erro total sem a hora de 4.000 €/MWh (€) |
|---|---:|---:|---:|---:|
| Linha de base (lag 168 h) | 69,97 | 11,18 | 15.202.621 | 15.170.424 |
| **Modelo** | **49,28** | **8,03** | **10.920.833** | **10.878.039** |
| Variação | −29,6% | −28,2% | −28,2% | −28,3% |

### Por `is_consumption`

| Série | MAE base | MAE modelo | Variação | Erro total base (€) | Erro total modelo (€) |
|---|---:|---:|---:|---:|---:|
| Produção (0) | 62,50 | 37,90 | −39,4% | 6.604.052 | 3.881.200 |
| Consumo (1) | 77,44 | 60,67 | −21,7% | 8.598.569 | 7.039.633 |

### Por estação do ano

(Entendi "estação" como estação do ano; inverno = dez–fev, primavera = mar–mai, verão = jun–ago, outono = set–nov. Os dados
de abr/2022 a mai/2023 cobrem as quatro, mas primavera tem 2 meses de 2022 e 3 de 2023.)

| Estação | n | MAE base | MAE modelo | Variação | Erro total base (€) | Erro total modelo (€) |
|---|---:|---:|---:|---:|---:|---:|
| Inverno | 287.760 | 46,43 | 33,40 | −28,1% | 1.966.392 | 1.594.764 |
| Primavera | 486.276 | 89,93 | 63,83 | −29,0% | 4.001.496 | 2.839.442 |
| Verão | 292.560 | 75,84 | 51,76 | −31,7% | 5.708.524 | 3.932.070 |
| Outono | 295.744 | 54,25 | 38,37 | −29,3% | 3.526.208 | 2.554.557 |

Por estação e série (MAE base → modelo): inverno produção 9,83 → 6,64 e consumo 83,03 → 60,16; primavera 94,05 → 60,49 e
85,81 → 67,17; verão 82,03 → 47,22 e 69,64 → 56,31; outono 42,55 → 21,96 e 65,94 → 54,78. O modelo vence em todas as oito
células, e o ganho em euros acompanha o do MAE.

### Por janela (MAE em kWh, base → modelo)

J1 75,46 → 58,54; J2 80,65 → 55,09; J3 65,77 → 44,03; J4 48,96 → 36,21; J5 45,66 → 33,49; J6 69,13 → 46,96; J7 105,71 → 71,51.
A J1 treina só com o inverno (set/2021–mar/2022) e prevê a primavera, e o modelo ainda vence, mas é a janela com menos
história de estações. Os valores por segmento e por janela, com euros, estão em `resultados/modelo_metricas.json`.

### O que o modelo usa

Pelo ganho do LightGBM treinado com todo o alvo até 2023-05-29 (`resultados/modelo_importancia.json`): 95,8% vêm dos lags e
médias do alvo (`media_7d_mesma_hora` 62%, `lag_168h` 20%), 1,5% do clima previsto e dos graus-dia, 0,2% do clima medido,
0,12% do feriado e 0,1% da neve. A modelagem em nível com lags faz quase todo o trabalho; o clima, o feriado e a neve
acrescentam pouco no MAE geral. Isso não diz que sejam irrelevantes para casos específicos (dia de frio, feriado), que
este PR não mediu separadamente.

## 5. Comparação obrigatória: com e sem a correção de fuso do histórico (H01)

Mesmo modelo, mesmas janelas, mesma semente; muda só o horário do clima medido (atributos `hist_*`): com a decisão 1
(rótulo UTC+3 convertido para a hora local) contra o rótulo usado como se fosse hora local.

| | MAE geral (kWh) | Erro total (€) | MAE no inverno (kWh) |
|---|---:|---:|---:|
| Com correção (decisão 1) | 49,18 | 10.933.486 | 33,372 |
| Sem correção | 49,08 | 10.930.706 | 33,097 |

(Aqui as 1.367.540 linhas de todas as janelas, não só as da linha de base.)

**Conclusão, pelos números do inverno.** O inverno é a única estação em que a correção desloca as horas do histórico
(no verão o rótulo e a hora local coincidem), então é onde a comparação tem informação.

- **Inverno: a correção piora o modelo, por uma margem pequena e mensurável.** O MAE com correção é 0,275 kWh maior
  (33,372 contra 33,097). A diferença por dia (90 dias de inverno) tem intervalo de 95% por bootstrap de +0,09 a +0,45
  kWh, que **não inclui zero**. Como régua de ruído, trocar a semente (42 → 43) no inverno muda o MAE em apenas 0,005 kWh
  (33,372 contra 33,367): a diferença da H01 no inverno é cerca de 55 vezes maior que a variação por semente nessa estação.
- **No total, a comparação é inconclusiva.** A diferença por dia (com − sem) em 426 dias é +0,11 kWh, com intervalo de 95%
  de −0,03 a +0,25, que inclui zero; em euros, 0,03%. O ruído da semente medido no total (0,72 kWh; 48,46 contra 49,18)
  vem sobretudo da primavera e do verão e **não vale como régua para o inverno**, então não dá para dizer que a diferença
  geral está "abaixo do ruído" e usar isso para descartar o resultado do inverno.
- **O que isto não diz:** o modelo só usa o clima medido de 48 h antes (os `hist_*` somam 0,2% do ganho), e a evidência da
  H01 era a correlação do clima medido da mesma hora com a produção (ganho de 0,05 a 0,06 no inverno). Por que a correção
  não ajudaria aqui é uma hipótese não testada: o modelo pode usar o `hist_*` de forma que a hora local atrapalha. Uma só
  semente por variante também limita a conclusão.

**Decisão (portão):** a correção de fuso do histórico **fica mantida por prazo**, apesar do resultado do inverno. A
revisão da decisão 1 (rodar várias sementes, olhar a hora de cada `hist_*` e decidir se a correção segue) está nas
pendências de `agentes/evolucao-processo.md` e em `hipoteses/decisoes.md` (decisão 16).

### Só se sobrar tempo: graus-dia com base 10 °C contra 15 °C

Base 15 °C: MAE 49,18 e 10.933.486 €; base 10 °C: 49,60 e 11.027.547 €. A diferença por dia é de −0,41 kWh a favor da base 15
(IC 95% de −0,63 a −0,22), no sentido da decisão 12, mas **menor que o ruído da semente (0,72 kWh)**. Inconclusivo: não
sustenta trocar a base nem confirma a vantagem da 15.

## 6. Limites e pendências

Decisões de prazo (portão):
- **Decisão 15 (truncagem da neve e da precipitação previstas) dispensada por prazo.** Ela pede rodar o modelo de inverno
  com e sem a truncagem; isso não foi feito (exigiria reprocessar a previsão sem a truncagem). O `com_neve` não muda com ela
  (PR-02) e a neve responde por 0,1% do ganho, então o efeito esperado no modelo é desprezível, mas é inferência, não
  medida. A truncagem também afeta `prev_snowfall` e `prev_total_precipitation`, que não passam pela neve acumulada.
- **Decisão 11 (modelo único contra modelos separados, H22) continua aberta.** Este PR usa modelo único porque a tarefa
  deixou os separados fora do escopo, mas a decisão 11 pedia decidir isso no PR-04 com capacidade igual; não foi decidido.
- **Decisão 1 (correção de fuso, H01) mantida por prazo**, com o resultado do inverno a favor de não corrigir (seção 5).
  Revisão nas pendências de `agentes/evolucao-processo.md`.

Pendências dos achados baixos da verificação (`agentes/registro/PR-04/verificacao.md`), sem correção neste PR:
- **Grau-dia base 10 contra 15 °C (achado 5):** a sensibilidade da H24 foi feita em fev–mai/2023, período que está dentro de
  J6–J7 desta comparação, então a comparação não é fora da amostra. "No sentido da decisão 12" vale só no total: nas estações
  frias a base 10 tem MAE menor (inverno 33,313 contra 33,372; outono 38,258 contra 38,296). O ruído de 0,72 kWh é do total, não
  de cada estação. A conclusão segue "inconclusiva".
- **Hora repetida do outono (achado 6):** o comentário em `atributos.py` diz que fica a primeira ocorrência, mas o filtro
  `~hora_repetida` descarta as duas (as agregações diárias previstas desses dias usam 23 h; `hist_*_lag48h` fica nulo às 03h dois
  dias depois). Efeito pequeno; corrigir o comentário ou o filtro.
- **Descrição do teste com dados reais (achado 7):** `test_atributos_reais_nao_mudam_quando_o_futuro_muda` só envenena o alvo;
  nas outras bases ele compara as bases completas com o recorte de `disponivel_para`. O envenenamento de todas as bases está só
  no teste sintético. A frase da seção 2 que lista tudo o que o teste troca por lixo vale para o teste sintético.
- **Testes de aceite leem o JSON (achado 10):** "supera a linha de base" e "erro em euros documentado" leem
  `modelo_metricas.json`; uma regressão no código só aparece quando o JSON é regerado.
- **Estado global e validação em `prever` (achado 11):** `prever(D)` sem argumentos usa o último modelo do módulo (`_ULTIMO`) e
  não valida tipo nem intervalo de `D`. Resolver no PR-06, antes de expor numa API.
- **Versão do LightGBM (achado 9):** a dependência ficou fixada em `lightgbm==4.7.0`, porque a reprodutibilidade bit a bit só
  vale para ela.

Limites do estudo:
- **Uma só semente por variante.** A diferença entre sementes (0,72 kWh no total) varia por estação (no inverno, 0,005 kWh;
  na primavera, 1,40); um estudo firme pediria várias sementes por variante (≈14 min cada).
- **Modelo único.** Pesos por preço (H23) ficam fora do escopo.
- **Hiperparâmetros não ajustados além da perda e do número de árvores**, de propósito, para não ajustar na avaliação.
- **Segmentos novos:** `prever(D)` cobre os segmentos da foto do cliente de D-2; segmentos sem história entram com lags nulos
  (o LightGBM aceita nulos). Um segmento que só aparece no alvo de D e não está na foto de D-2 fica sem previsão (180
  segmentos-dia em 49 dias do período).
- **Memória e tempo:** cerca de 400 MB de atributos para 2 milhões de linhas; a avaliação completa (4 variantes × 7 janelas)
  leva cerca de 14 minutos em 4 núcleos.
- **Dependência nova:** `lightgbm==4.7.0` (a biblioteca pedida na tarefa).
