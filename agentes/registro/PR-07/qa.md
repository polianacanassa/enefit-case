# QA — PR-07

Veredito: APROVADO COM RESSALVAS

HEAD testado: `2b63da4`. Testes: `tests/funcionais/test_pr07_funcional.py` (32 passam, 1 xfail estrito do achado R3).
Suíte completa: 734 passaram, 9 xfail, nenhuma falha (10 min 37 s).

Os seis critérios passaram fora do Docker. A imagem não foi construída e o compose não subiu (sem daemon e com
`deb.debian.org` bloqueado): o objetivo literal, `DIA_D=2023-05-30 docker compose up --build`, continua não verificado.

## Critérios de aceite
Nomes dos testes sem o prefixo `test_`.

| Critério | Teste | Resultado |
|---|---|---|
| Com `DIA_D`, o job sai com 0 e grava `previsoes_modelo.parquet` no formato, só com o dia D | `c1_job_real_termina_com_zero...`, `c1_linhas_reais_e_precos...`, `c1_modelo_cobre_as_mesmas_linhas...` (job real, só com `src`, `app` e `scripts`, como na imagem) | Passou. 3.120 linhas (65 segmentos × 2 × 24); real e preço batem com `train.csv` e `electricity_prices.csv` |
| Treino cortado em D-2, corte calculado pelo job | `c2_job_calcula_o_corte_d_menos_2...` (2 dias), `c2_envenenar_o_futuro...` | Passou. Adulterar o que não existia às 11h de D-1 não muda nenhuma previsão do job |
| Painel lista `baseline` e `modelo` | `c3_painel_lista_as_duas_fontes...`, `c3_filtros...`, `c3_periodo_padrao...` | Passou (AppTest). Ver R1 |
| O teste com o pacote real falha no código anterior | `c4_teste_com_pacote_real_falha_no_codigo_anterior...`, `c4_cada_falha_do_diagnostico...` (3 mutações) | Passou. Em `bd92b0b` os 2 casos falham com `no attribute 'treinar'`; cada uma das três falhas de código, sozinha, também derruba o teste |
| O painel só sobe se o job terminar com sucesso | `c5_compose_interpretado...`, `c5_dia_d_invalido...`, `c5_dia_fora_dos_dados...` | Passou na configuração (`docker compose config`) e nos códigos de saída. **A espera em execução não foi verificada** |
| Sem `DIA_D`, só a linha de base | `c6_sem_dia_d_grava_so_a_linha_de_base_igual`, `c6_rodar_sem_dia_d_nao_apaga...` | Passou em volume novo: linha de base idêntica à da rodada com `DIA_D`. Ver R4 |

Referências em 30/05/2023: MAE de 72,42 kWh e erro de 14.299 € no modelo; 91,91 kWh e 16.919 € na linha de base. É um
único dia, serve de sanidade e não de avaliação.

## Casos extremos
| Caso | Comportamento esperado | Obtido | Passou? |
|---|---|---|---|
| Segmento sem nenhum histórico, na foto de D-2 (sintético) | prever | 48 linhas com previsão, real nulo | Sim |
| Segmento com um dia de histórico, (14,1,2) | fora antes da foto, previsto depois | fora em 02/11/2022, 48 linhas em 03/11/2022 | Sim |
| Segmento que some, (7,0,2) | não prever | fora de 30/05/2023 | Sim |
| Segmento na foto de D-2 sem alvo em D, (11,0,2) em 28/05/2023 | prever, real nulo | 48 linhas com real e `erro_eur` nulos | Sim (ver R3) |
| Troca de horário: 26/03/2023 e 30/10/2022 | sem 03h e sem duplicata | 3.036 e 3.128 linhas, 23 horas, iguais ao alvo não nulo | Sim |
| Previsão do tempo ausente: um condado e a rodada inteira | não cair | 3.120 linhas com previsão, **sem nenhum aviso** | Sim (ver R6) |
| Condado 12, sem estação | clima pela média nacional | previsto, clima previsto e medido sem nulo | Sim |
| Primeiros dias dos dados | erro claro antes de haver alvo | 03/09/2021: `ValueError` "sem alvo para treinar"; 04/09/2021 prevê | Sim |
| Pico de 4.000 €/MWh, 17/08/2022 18h | entra no total, sai do total sem pico | confere | Sim |
| Preço negativo, 28/05/2023 (8 horas) | `erro_eur` negativo | confere | Sim |
| 31/05/2023 (preços terminam antes do alvo) | real presente, € nulo sem preço | só a hora 0 tem preço; 2.990 das 3.120 linhas sem € | Sim (ver R2) |
| `DIA_D` inválido (`amanha`) | código 1, mensagem, sem arquivo | confere | Sim |
| `DIA_D=2023-06-01` (dia seguinte ao fim dos dados) | falhar sem gravar o modelo | job real: código 1, traceback "sem foto do cliente em 2023-05-30"; a linha de base é gravada | Sim (mensagem fora do escopo) |

Os casos com dados reais, exceto 30/05/2023 e 01/06/2023, usam um modelo de 5 árvores: conferem linhas, chaves, nulos
e contas, não a qualidade da previsão.

## Ressalvas
Nenhuma descumpre critério de aceite. R1 a R4 aparecem para o usuário agora que o modelo passou a gerar arquivo.

| # | Onde | Achado | Como reproduzir |
|---|---|---|---|
| R1 | `app/painel.py:43`, `app/painel.py:51-52` | O painel abre na fonte `modelo`, mas o período vem da linha de base (01/04/2022 a 31/05/2023). O modelo só tem o dia D: MAE e euros são de um dia, sob um período de 14 meses, sem aviso. Escolher um período sem D mostra "Nenhuma linha" e esconde a comparação. | Abrir o painel depois do job com `DIA_D=2023-05-30`. |
| R2 | `README.md:53-54` | O dia do exemplo, `DIA_D=2023-05-31`, é o pior possível para o erro em €: só 1 das 24 horas tem preço. A tarefa usa 2023-05-30, que tem as 24. | Seguir o README. |
| R3 | `app/painel.py:68-69`, `app/dados_painel.py:70` | A legenda conta como "linhas sem preço" as linhas sem consumo real. Em 28/05/2023 diz "48 linhas sem preço", e todas têm preço. O gráfico também soma o previsto dessas linhas sem o real correspondente. | `test_legenda_do_painel_nao_chama_de_sem_preco...` (xfail). |
| R4 | volume `resultados`, `scripts/job.py:116-121` | Rodar sem `DIA_D` depois de uma rodada com `DIA_D` não apaga `previsoes_modelo.parquet`: o painel continua mostrando o modelo do dia anterior. | Job com `DIA_D`, depois sem, na mesma pasta. |
| R5 | `README.md:207-209` | Texto desatualizado: cita `prever(objeto, dia)` e diz que a integração com o modelo real não está registrada (já apontado pelo verificador). | Leitura. |
| R6 | `src/modelo/` (fora do escopo deste PR) | Sem a previsão do tempo, o job prevê e sai com 0, sem registrar que faltou o dado. | `test_previsao_do_tempo_ausente...` |

## Usabilidade e README (modo final)
Não se aplica (modo PR). Medições desta execução, fora do Docker, com os dados já presentes e 4 núcleos:

- Job com `DIA_D=2023-05-30` em Python 3.12.3 (a versão da imagem): 88 s, pico de 2,7 GB de memória.
- Mesma previsão em Python 3.12 e 3.13 (diferença máxima 0,0).
- `streamlit run app/painel.py` em Python 3.12: `/_stcore/health` responde `ok` e a página responde 200.

## Não verificado
- Construção da imagem, `libgomp1` e import do `lightgbm` dentro dela.
- `docker compose up` e `docker compose run --rm job`: espera do painel, volumes, usuário sem root e healthcheck.
- Painel num navegador: os filtros e métricas foram exercitados pelo AppTest, sem inspeção visual do gráfico.
- Download pela API do Kaggle (os dados já estavam em `data/`).
- Se a memória do Codespace comporta o pico do treino.
