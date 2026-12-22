# Relatório — PR-07: Job do dia D: o modelo volta a rodar no compose

Status: APROVADO PELO PROCESSO
Complexidade: média
Detalhe da criticidade: classificação do auditor (o processo não define critério). Muda o job que alimenta o painel e a imagem e o compose (`Dockerfile`, `docker-compose.yml`), e o painel passa a esperar o job. Não mexe em tratamento, atributo, modelo nem segredo. Nenhum achado alto ou crítico na verificação nem no QA. O compose e a imagem Docker não foram executados em nenhuma etapa (ver "Não verificado").
Escopo: 22 arquivos / +1148 −37 linhas (inclui `agentes/registro/`; sem o registro: 18 arquivos / +873 −37)
Revisões: 1

## Etapas
| Etapa | Veredito | Resumo (1 linha) |
|---|---|---|
| Tarefa (programador) | — (etapa de entrada, sem veredito) | `tarefa.md`: quatro falhas do job com o modelo, seis critérios de aceite e a revisão 1 da responsável com 11 itens |
| Verificação (verificador) | APROVADO COM RESSALVAS | Revisão 1 (HEAD `2d010d7`): os 5 achados da primeira rodada estão resolvidos; 2 baixos novos (V6, V7). Suíte 743 passaram, 8 xfail; job real com `DIA_D=2023-05-30` gera o arquivo sem vazamento |
| QA (qa) | APROVADO COM RESSALVAS | Revisão 1 (HEAD `2d010d7`): R1 a R6 resolvidas; 1 ressalva baixa nova (R7). Suíte 754 passaram, 8 xfail; imagem Docker e `docker compose up` não verificados |
| Auditoria (auditor) | APROVADO PELO PROCESSO | `scripts/auditar_pr.py PR-07 --base origin/main`: 7 de 7 checagens OK. Não aprova o merge |

## Achados que pedem atenção humana

Lista completa, sem resumo: os achados da verificação e do QA, da revisão atual e das anteriores. A coluna "Situação" segue o que o próprio verificador ou QA registrou na revisão 1.

### Verificação, revisão 1 (achados novos, abertos)
- **V6 (baixa)** — `scripts/job.py:121`. O job apaga `previsoes_modelo.parquet` mesmo sem `DIA_D` e sem registrar no log. Fora do Docker, `modelo.avaliar` grava a avaliação completa nesse mesmo caminho (`src/modelo/avaliar.py:149`; cerca de 14 min para refazer, segundo `docs/modelo.md`). O README avisa disso só na seção do Docker. Evidência: com um arquivo de teste nesse caminho e `DIA_D` vazio, o job sai com código 0, o arquivo some e o log não cita a remoção.
- **V7 (baixa)** — `app/dados_painel.py:64-72`, `app/painel.py:65-67`. Se a seleção não tem nenhum valor real, o painel mostra MAE `nan` e erro de `0` €, que pode ser lido como erro zero. O gráfico e a legenda já tratam o caso no delta, mas as métricas não. Com os dados da competição o caso não ocorre num dia inteiro. Evidência: `AppTest` com a previsão de 30/05 sem os valores reais: `MAE nan`, `Erro em € 0`.

### QA, revisão 1 (ressalva nova, aberta)
- **R7 (baixa)** — `scripts/job.py:121`. O job apaga `resultados/previsoes_modelo.parquet` também quando ele veio de `python -m modelo.avaliar` (cerca de 14 min para gerar, `docs/modelo.md:19`). Vale para a execução sem Docker, que usa a mesma pasta. É efeito do item 6 da revisão 1; o `README.md:59` avisa, mas só na seção do Docker. Reprodução: rodar `modelo.avaliar` e depois `scripts/job.py`.

### Verificação, primeira rodada (situação na revisão 1)
- **1 (média)** — `docker-compose.yml:22`, `scripts/job.py:92-94`. Uma falha só do modelo impedia o painel de subir, mesmo com a linha de base gravada. Um `DIA_D` bem formado, mas fora do alcance dos dados, saía com traceback. Situação: **resolvido** na revisão 1 (código 1 e mensagem com o período aceito, antes de treinar; 2021-09-03, 2023-06-01 e 2024-01-01 são recusados; 2021-09-04 e 2023-05-31 funcionam). O painel continua sem subir se o job falhar, como o README avisa.
- **2 (baixa)** — `README.md:207-209`. Texto desatualizado (`prever(objeto, dia)` e integração não registrada). Situação: **resolvido** (README traz `prever(dia, modelo)` e cita o teste de integração).
- **3 (baixa)** — `README.md:40-44`. Descrição do job e tempo de 48 s valiam só sem o modelo. Situação: **resolvido** (o README separa o tempo sem e com o modelo).
- **4 (baixa)** — `tests/modelo/test_job_pacote_real.py:20-31`. O teste trocava `dados.pipeline` por uma cópia escrita à mão. Situação: **resolvido** (`tests/test_job_ponta_a_ponta.py` roda job, pipeline e modelo reais).
- **5 (baixa)** — `requirements.txt` (não alterado). `pip-audit` aponta CVE-2026-92786 em `lightgbm` 4.7.0 e CVE-2026-137940 em `pillow` 13.0.0 (transitiva), sem versão corrigida indicada. Situação: **resolvido no que cabe ao PR**: as CVEs estão documentadas em `requirements.txt` e `tests/test_dependencias.py` barra o uso que expõe a do `lightgbm`. **Sem versão corrigida para as duas**, continua aberto na prática.

### QA, primeira rodada (situação na revisão 1)
O QA não atribuiu severidade a R1 a R6. Nenhuma descumpriu critério de aceite.
- **R1** — `app/painel.py:43`, `app/painel.py:51-52`. O painel abria na fonte `modelo` com o período da linha de base, sem aviso. Situação: **resolvida** (cada fonte abre com o próprio período; a legenda o mostra).
- **R2** — `README.md:53-54`. O exemplo `DIA_D=2023-05-31` tem só 1 das 24 horas com preço. Situação: **resolvida** (README usa 2023-05-30 e avisa sobre 31/05).
- **R3** — `app/painel.py:68-69`, `app/dados_painel.py:70`. A legenda chamava de "sem preço" as linhas sem consumo real. Situação: **resolvida** (legenda diz "sem valor real"; gráfico soma previsto e real nas mesmas linhas).
- **R4** — volume `resultados`, `scripts/job.py:116-121`. Rodar sem `DIA_D` depois de uma rodada com `DIA_D` não apagava o `previsoes_modelo.parquet`. Situação: **resolvida** (rodada sem `DIA_D` e rodada fora do período apagam o arquivo anterior; ver R7 acima).
- **R5** — `README.md:207-209`. Mesmo achado 2 da verificação. Situação: **resolvida**.
- **R6** — `src/modelo/` (fora do escopo do PR). Sem a previsão do tempo, o job previa e saía com 0, sem registrar. Situação: **resolvida** (há `UserWarning` com o número de linhas; sem aviso falso nos dias de teste).
- Traceback em `DIA_D=2023-06-01` (item do QA, sem ID). Situação: **resolvida** (código 1 e mensagem com o período aceito).

### Não verificado (declarado pela verificação e pelo QA)
Isto não é achado de código, mas é o que o portão do merge precisa saber. O objetivo literal do PR, `DIA_D=2023-05-30 docker compose up --build`, **não foi executado** em nenhuma etapa.
- Construção da imagem, instalação de `libgomp1` na `python:3.12-slim` e import do `lightgbm` dentro dela.
- `docker compose up` e `docker compose run --rm job`: espera do painel pelo job (`condition: service_completed_successfully`, só checada na configuração), volumes, usuário sem root, healthcheck.
- Os testes rodaram em Python 3.13 e 3.12 (QA); a imagem usa 3.12. A verificação rodou só em 3.13.
- Memória do Codespace: o pico medido fora do Docker é de 2,7 GB (README: 2,8 GB); não há comparação com o limite do Codespace.
- Painel num navegador: filtros e métricas foram exercitados pelo `AppTest`, sem inspeção visual do gráfico.
- `DIA_D=NaT` ainda sai com traceback, e formatos ambíguos ainda são aceitos. São limitações anteriores ao PR, já listadas no README e cobertas por xfail.

### Observações do auditor (registro, não são achados de verificação)
- Os papéis de programador nesta entrega (implementação e revisão 1) foram feitos pela sessão principal, não pelo subagente `programador`. Está declarado nas linhas de `uso_ia_execucoes.csv` e na descrição colada abaixo. O script não checa isso.
- Alterações do programador em testes do PR-06 e do PR-07 (`tests/funcionais/test_pr06_funcional.py`, `tests/funcionais/test_pr07_funcional.py`): o QA as considerou legítimas e o item está no próprio relatório do QA. Estão no histórico do PR.
- A checagem de ordem do script ficou em OK com o `--base origin/main`. A ordem das etapas foi conferida pelo script, não relida à mão.

## Descrição do programador

## Objetivo
Fazer `DIA_D=... docker compose up --build` gerar `resultados/previsoes_modelo.parquet`, para o painel mostrar as fontes `baseline` e `modelo`. Tarefa em `agentes/registro/PR-07/tarefa.md`.

**Falta:** a revisão humana do relatório (portão do merge) e o teste do Docker, que a responsável fará depois do merge.

## O que mudou
**Implementação**
- `src/modelo/__init__.py` exporta `treinar` e `prever`.
- `scripts/job.py` passa os Parquet tratados (`PROCESSADO_DIR`) ao modelo e chama `prever(D, modelo)`.
- `Dockerfile` instala `libgomp1`, exigida pelo LightGBM.
- `docker-compose.yml`: o painel só sobe se o job terminar com sucesso.

**Revisão 1** (todas as ressalvas da verificação e do QA)
- `DIA_D` fora do período dos dados sai com mensagem e o período aceito, antes de treinar.
- Painel: o período segue a fonte escolhida; "sem preço" e "sem real" são contados separados.
- Cada rodada do job apaga o `previsoes_modelo.parquet` anterior.
- Aviso quando falta a previsão do tempo.
- README, testes novos (inclusive job, tratamento e modelo reais juntos) e registro das vulnerabilidades sem versão corrigida (`lightgbm`, `pillow`).

**Testes do QA alterados pelo programador** (`test_pr06_funcional.py` e `test_pr07_funcional.py`), porque descreviam o comportamento anterior. O QA conferiu as alterações e as considerou legítimas.

## Decisões e alternativas descartadas
- Corrigir o job para o contrato do modelo (`prever(D, modelo)`), em vez de mudar a assinatura do modelo.
- O painel continua sem subir quando o job falha, como pedido; a mensagem do job passa a dizer o motivo.

## Como testar localmente
```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
DIA_D=2023-05-30 docker compose up --build
```

- Suíte completa (QA, revisão 1): 754 passaram, 8 xfail.
- Job real fora do Docker: cerca de 90 s em 4 núcleos, pico de 2,7 GB.
- **Não verificado:** build da imagem com o `apt-get` e `docker compose up`.

## Riscos conhecidos
- Se o job falhar, o painel não sobe, nem com resultados antigos no volume. O motivo aparece em `docker compose logs job`.
- (baixa) Fora do Docker, o job apaga também o `previsoes_modelo.parquet` gerado por `python -m modelo.avaliar`, que leva cerca de 14 min para refazer.
- (baixa) Numa seleção sem nenhum valor real, o painel mostra MAE `nan` e erro de 0 €.
- `DIA_D=NaT` ainda sai com traceback (anterior a este PR).

## Código de terceiros (com links)
Nenhum.

## Notas para próximas tarefas
- Decidir se o job deve preservar a avaliação completa de `modelo.avaliar`.
- Mostrar "sem dado" no lugar de `nan` e 0 € no painel.

---
🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01Afg292PvNpNJrafgQz1EGL


## Uso de IA
PR-07,PR-07,APROVADO PELO PROCESSO,média,"média: muda o job que alimenta o painel e a imagem e o compose (Dockerfile, docker-compose.yml), e o painel passa a esperar o job; sem tratamento, atributo, modelo nem segredo; nenhum achado alto ou crítico; o compose e a imagem Docker não foram executados",22,1185,1,,,,,,,,,,"Consolidado de uso_ia_execucoes.csv (frente PR-07): diagnóstico (sessão principal, medido: 1403 tokens de entrada, 9132 de saída, 0,65 usd; o contador pode incluir o começo da implementação); programador (sessão principal) 2 execuções (implementação e revisão 1); verificador 2 (verificação e revisão 1); qa 2 (1ª rodada e revisão 1); auditor 1 (esta). Implementação e revisão no papel de programador feitas pela sessão principal, não pelo subagente programador. Modelo omitido por regra da sessão: pct_* vazios. usd_total não calculado: só o diagnóstico tem usd medido (0,65); as demais execuções são estimado, sem tokens nem usd. Escopo = git diff --shortstat origin/main...HEAD (22 arquivos, inclui agentes/registro; sem o registro: 18 arquivos, +873 −37). Achados baixos abertos: V6, V7, R7. Auditoria: scripts/auditar_pr.py PR-07 --base origin/main, 7 de 7 checagens OK; não aprova o merge."
