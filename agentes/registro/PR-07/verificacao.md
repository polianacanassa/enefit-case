# Verificação — PR-07

Veredito: APROVADO COM RESSALVAS

O veredito acima é o atual, dado na Revisão 1 (HEAD `2d010d7`, seção no fim do arquivo). O texto e a tabela a seguir são da primeira verificação.

HEAD verificado: `4bc6059b495fc5089216a70054a29fc0ee1d29cf`. Base: `origin/main` = `bd92b0b37eb56d2470c915d86ce5725a10f38522`.
Entrada: o diff sem `agentes/registro` (9 arquivos, +107 −25) e o código do repositório. Não li a descrição do PR, as mensagens de commit nem os outros arquivos desta pasta. O texto dos pedidos da responsável à sessão principal veio junto com a minha chamada.

Nenhum achado crítico ou alto. O job gera a previsão do modelo com os dados reais, fora do Docker, sem vazamento. A principal ressalva é o achado 1.

## Achados
| # | Severidade (crítica/alta/média/baixa) | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| 1 | média | B (parada com mensagem clara) | `docker-compose.yml:22`, `scripts/job.py:92-94` | Uma falha só do modelo agora impede o painel de subir, mesmo com a linha de base já gravada. Um `DIA_D` bem formado, mas fora do alcance dos dados, sai com traceback, porque `main` só trata `ErroJob`. Isso inclui 2023-06-01, o dia seguinte ao fim do alvo. O README avisa que o painel não sobe se o job falhar, mas não diz quais dias são aceitos. | Rodei `job.main()` com as bases reais tratadas, tratamento e linha de base trocados por substitutos e o LightGBM reduzido a 5 árvores. `2023-06-01`: `ValueError: sem foto do cliente em 2023-05-30`. `2023-06-02` e `2024-01-01`: mesmo erro. `2021-09-01`: `ValueError: sem alvo para treinar até 2021-08-30`. Nos quatro casos `previsoes_baseline.parquet` já existia. `abc` sai com mensagem e código 1. O efeito no painel decorre de `condition: service_completed_successfully`; não subi o compose. |
| 2 | baixa | A (afirmações) | `README.md:207-209` | O texto ficou desatualizado com este PR: ainda cita `prever(objeto, dia)` e diz que a integração do job com o modelo real não está registrada. | O contrato em `scripts/job.py:9` é `prever(dia, objeto)`, e `tests/modelo/test_job_pacote_real.py` testa o job com o pacote real. |
| 3 | baixa | A (afirmações) | `README.md:40-44` | A descrição do serviço `job` e o tempo de 48 s valem só sem o modelo. O passo do modelo não é citado ali, e o painel agora espera por ele. | Com `DIA_D=2023-05-30` e os dados já presentes, o job levou 1 min 38 s nesta máquina (4 núcleos), sem outra carga. |
| 4 | baixa | A (cobertura de teste) | `tests/modelo/test_job_pacote_real.py:20-31` | O teste troca `dados.pipeline` por uma cópia escrita à mão dos nomes de arquivo e de colunas. Se o pipeline mudar um nome, este teste continua passando. Nenhum teste da suíte roda job, pipeline real e modelo real juntos: o de `tests/funcionais/test_pr06_funcional.py` usa pipeline real com modelo falso. | Leitura dos dois testes. A cadeia completa funciona hoje: rodei à mão (ver abaixo). |
| 5 | baixa | B (dependências) | `requirements.txt` (não alterado) | O `pip-audit` aponta CVE-2026-92786 em `lightgbm` 4.7.0 e CVE-2026-137940 em `pillow` 13.0.0 (transitiva). Nenhuma versão corrigida é indicada para o `lightgbm`. O PR não introduz as dependências, mas é ele que faz o job carregar o `lightgbm`. | A falha do `lightgbm` exige um arquivo de modelo malicioso e previsão SHAP. Busca por `pred_contrib`, `model_file`, `load_model` e `model_str` em `src/`, `app/` e `scripts/`: nenhuma ocorrência. |

## O que rodei

- **Suíte completa:** 702 passaram, 8 xfail, nenhuma falha. Levou 18 min 39 s porque rodei o job real ao mesmo tempo em parte dela. O diff não acrescenta nenhum xfail.
- **Job real** (`scripts/job.py`, `DIA_D=2023-05-30`, saída fora do repositório): código 0, com `previsoes_baseline.parquet` e `previsoes_modelo.parquet`. O arquivo do modelo tem 3.120 linhas, só de 30/05/2023, sem chave repetida, e passa em `validar_formato`. O treino foi até 28/05/2023 (D-2).
- **Vazamento temporal:** alterei o alvo a partir de D-1, o cliente depois de D-2, o histórico depois do corte, as rodadas de previsão a partir de D e todos os preços; depois treinei e previ de novo. Diferença máxima em `previsto_kwh`: 0,0.
- **Cálculos:** `erro_eur` = \|erro em kWh\| × €/MWh ÷ 1000 confere em todas as linhas, e `real_kwh` é igual ao da linha de base. Nesse único dia o MAE é 72,42 kWh no modelo e 91,91 na linha de base. É checagem de sanidade, não avaliação.
- **Mutações numa cópia fora do repositório:** passar a pasta bruta, trocar a ordem dos argumentos de `prever`, tirar os exports de `modelo`, usar corte D-1, tirar `libgomp1` e voltar o `depends_on` à forma de lista. As seis fazem pelo menos um teste falhar.
- **libgomp:** `ldd` em `lib_lightgbm.so` mostra dependência de `libgomp.so.1`, e o pacote Python não a traz. A afirmação do `Dockerfile:5` procede.
- **Compose:** `docker compose config` aceita o arquivo e mostra a condição, a porta só em `127.0.0.1` e `resultados` somente leitura no painel.
- **Segurança:** `bandit` em `src/`, `scripts/` e `app/` dá 8 avisos baixos, nenhum médio ou alto. Não há segredo no diff. `data/` e `.env` seguem ignorados. A imagem continua com `USER app`.

## Itens do checklist não aplicáveis

- Divisão de treino e validação, junções e tratamentos: o diff não os altera.
- SQL e usuário somente leitura: nenhuma parte do código conecta a um banco.
- Caminhos vindos de entrada do usuário: `DIA_D` não entra em nenhum caminho de arquivo.
- GitHub Actions e `.claude/agents/`: não há workflows, e o PR não mexe nos agentes.
- Hipóteses: nenhuma citada na tarefa.

## O que não consegui verificar e por quê

- **O modelo dentro do container.** Não construí a imagem nem subi o compose (a revisão é estática). A instalação de `libgomp1` na `python:3.12-slim`, o import do `lightgbm` ali e a espera do painel pelo job seguem sem teste real. O próprio README diz que esse caminho não foi testado do zero.
- **Python 3.12.** Os testes rodaram em Python 3.13; a imagem usa 3.12.
- **Memória no Codespace.** Não medi o pico do treino nem o comparei com o limite da máquina.

## Revisão 1

HEAD verificado: `2d010d796c46dc45d10a2b3d46a5182b146b4735`. Delta: `git diff 9201fd7 2d010d7`, sem `agentes/registro` (13 arquivos, +192 −42).
Tudo rodou num clone desse commit fora do repositório. Não li a descrição do PR, as mensagens de commit nem a tarefa.

Os cinco achados anteriores foram resolvidos. O delta traz dois achados baixos, nenhum bloqueia.

### Achados anteriores
| # | Situação | Evidência |
|---|---|---|
| 1 | resolvido | Um `DIA_D` fora dos dados sai com código 1 e mensagem com o período aceito, antes de treinar. Com os dados reais, 2021-09-03, 2023-06-01 e 2024-01-01 são recusados; 2021-09-04 e 2023-05-31, os limites citados no README, funcionam. O painel continua sem subir se o job falhar, como o README avisa. |
| 2 | resolvido | `README.md` traz `prever(dia, modelo)` e cita o teste de integração. |
| 3 | resolvido | O README separa o tempo sem e com o modelo. Os números são coerentes com os meus: 1 min 38 s na primeira verificação, sem outra carga, e pico de 2,69 GB agora (README: 2,8 GB). |
| 4 | resolvido | `tests/test_job_ponta_a_ponta.py` roda job, `dados.pipeline` e modelo reais. Renomear um arquivo de saída do pipeline faz o teste falhar. |
| 5 | resolvido no que cabe ao PR | As CVEs estão documentadas em `requirements.txt`, e `tests/test_dependencias.py` barra o uso que expõe a do `lightgbm`. O `pip-audit` segue sem versão corrigida para as duas; 4.7.0 e 13.0.0 são as últimas publicadas. |

### Achados novos
| # | Severidade (crítica/alta/média/baixa) | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| 6 | baixa | A (tratamentos) | `scripts/job.py:121` | O job apaga `previsoes_modelo.parquet` mesmo sem `DIA_D` e sem registrar no log. Fora do Docker, `modelo.avaliar` grava a avaliação completa nesse mesmo caminho (`src/modelo/avaliar.py:149`; cerca de 14 min para refazer, segundo `docs/modelo.md`). O README avisa disso só na seção do Docker. | Com um arquivo de teste nesse caminho e `DIA_D` vazio, o job sai com código 0, o arquivo some e o log não cita a remoção. |
| 7 | baixa | A (cálculos) | `app/dados_painel.py:64-72`, `app/painel.py:65-67` | Se a seleção não tem nenhum valor real, o painel mostra MAE `nan` e erro de `0` €, que pode ser lido como erro zero. O cálculo é anterior ao delta, que passou a tratar esse caso no gráfico e na legenda, mas não nas métricas. Com os dados da competição o caso não ocorre num dia inteiro. | `AppTest` com a previsão de 30/05 sem os valores reais: `MAE nan`, `Erro em € 0`, com a legenda "3,120 linhas sem valor real". |

### O que rodei

- **Suíte completa:** 743 passaram, 8 xfail, nenhuma falha.
- **Job real** com `DIA_D=2023-05-30`: código 0, sem aviso, e `previsoes_modelo.parquet` idêntico ao da primeira verificação. A checagem de vazamento continua valendo: o delta não muda atributos, recortes nem treino.
- **Painel** (`AppTest`, dados reais): o período acompanha a fonte escolhida, na ida e na volta. As métricas da linha de base continuam as mesmas (MAE 69,97; 15.202.621 €; 1.362.340 linhas).
- **Mutações num clone:** remoção do arquivo antigo, os dois limites do período, aviso de tempo ausente, contagem sem preço, soma do gráfico, período do painel e nome de arquivo do pipeline. As oito fazem algum teste falhar.
- **Testes alterados:** as mudanças em `test_pr06_funcional.py` e `test_pr07_funcional.py` acompanham o comportamento novo. O xfail removido passou a passar.
- **Segurança:** `bandit` com os mesmos 8 avisos baixos, e nenhum segredo no delta.

### O que não consegui verificar e por quê

- **O modelo dentro do container** segue sem teste real: não construí a imagem nem subi o compose.
- **`DIA_D=NaT`** ainda sai com traceback, e formatos ambíguos ainda são aceitos. São limitações já listadas no README e cobertas por xfail, anteriores a este PR.
