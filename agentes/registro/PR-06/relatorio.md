# Relatório — PR-06: Docker: job do dia D e painel

Status: APROVADO PELO PROCESSO
Complexidade: alta
Detalhe da criticidade: alta por dois motivos. (1) O job define o corte do treino do modelo (D-2), que era achado alto na verificação 1 e foi corrigido na revisão 1; um modelo que treine com o dia previsto vazaria o alvo. (2) O token do Kaggle passa pelo job e pelo compose. Classificação feita pelo escopo, não pela qualidade do código.
Escopo: 20 arquivos / +1742 −0 linhas (`git diff --shortstat origin/main...HEAD`, inclui `tests/funcionais/test_pr06_funcional.py`, isento da ordem por ser do QA)
Revisões: 1 (revisão 1 do programador: corrigiu os achados 1 a 4 da verificação 1, cada um com teste de regressão)

HEAD auditado: `e571d1b9eae6ba744ef70adbb5f9f4fde7b48cc4` (`claude/amazing-mendel-r5030k`, após `git fetch origin`; PR https://github.com/polianacanassa/enefit-case/pull/10)

Script `scripts/auditar_pr.py PR-06`: 7 de 7 checagens OK (arquivos de etapa, vereditos válidos, ordem das etapas, testes passando no estado final, sem `data/` nem `.env` no diff, hipóteses (nenhuma citada), linha de uso de IA para cada agente do PR).

Ordem das etapas (conferida pelos commits): implementação inicial (`5aa2c22` a `6232a19`, até 00:09:54) → verificação 1 (`552d8a6`, 00:26:24) → correção do programador (`d920940` e `a9f524d`, 00:31:18, último commit de código) → verificação do delta, revisão 1 (`4b02a1b`, 00:39:39) → QA (`e571d1b`, 00:52:14). A verificação do delta e o QA são posteriores ao último commit de código. A verificação 1 é anterior à correção, por isso o arquivo `verificacao.md` tem duas rodadas (a primeira e a seção "Revisão 1 (delta)"). Os commits de registro (uso de IA, incidente em `evolucao-processo.md`) não são código. Os testes do QA (`tests/funcionais/`) são isentos da ordem.

## Etapas
| Etapa | Veredito | Resumo (1 linha) |
|---|---|---|
| 1. Implementação (programador, inicial) | sem veredito (etapa de produção) | Job do dia D, painel Streamlit, Dockerfile sem root, compose, README, testes (commits `5aa2c22` a `6232a19`) |
| 2. Verificação (verificador, rodada 1) | APROVADO COM RESSALVAS | 1 alto (contrato do modelo sem corte), 1 médio (tratamento de `src/dados/` não executado), 8 baixos; build com apt não verificado |
| 1b. Revisão do programador (revisão 1) | sem veredito (etapa de produção) | Corrigiu os achados 1 a 4 com teste de regressão cada; achados 5 a 10 ficaram como pendências |
| 2b. Verificação, revisão 1 (delta) | APROVADO COM RESSALVAS | Achados 1 a 4 resolvidos (cada um com teste que falha no código antigo); 4 baixos novos (R1-1 a R1-4) |
| 3. Testes funcionais (QA) | APROVADO COM RESSALVAS | 57 passam e 5 xfail estritos de DIA_D; painel e job reais conferidos com a baseline; Docker não verificado (daemon e apt indisponíveis) |
| 4. Auditoria (auditor) | APROVADO PELO PROCESSO | Script 7/7 OK; relatório compilado; sessão principal sem linha de uso de IA (ver achados) |
| 5. Portão do merge | pendente (humano) | Não aprovado por este relatório: o auditor não aprova merge |

## Achados que pedem atenção humana

Lista integral, sem resumir. Achados baixos ficam aqui também, como o pedido.

### A. Pendências aceitas da verificação 1 (achados 5 a 10, todos baixos, sem correção)
Referência: `agentes/registro/PR-06/verificacao.md`.
- 5 (baixa): `DADOS_DIR` é ignorado por `baixar_dados.sh`, que grava sempre em `data/extraido`. Com `DADOS_DIR` diferente, o download vai para outro lugar e o job falha. No Docker os caminhos coincidem. (`verificacao.md:29`; `scripts/job.py:10`, `scripts/baixar_dados.sh`)
- 6 (baixa): painel usa a primeira fonte para opções de condado, segmento e limites de data; linhas do modelo fora desse recorte ficam inalcançáveis sem aviso. (`verificacao.md:30`; `app/painel.py:39`, `app/painel.py:44-52`)
- 7 (baixa): MAE e erro em € do painel misturam escolha (J1 a J4) e avaliação (J5 a J7) do lag. O número só de avaliação (73,22 kWh) não aparece. (`verificacao.md:31`; `app/painel.py:58-64`)
- 8 (baixa): `previsoes_modelo.parquet` antigo sobrevive a falha do job; gravação não é atômica; `st.cache_data` sem limite. (`verificacao.md:32`; `scripts/job.py:83-86`, `app/painel.py:29-35`)
- 9 (baixa): código copiado com `--chown=app:app`, gravável pelo usuário do container. (`verificacao.md:33`; `Dockerfile:18-20`)
- 10 (baixa): `streamlit>=1.36` sem teto; `python:3.12-slim` sem digest; `pytest` vai para a imagem final. (`verificacao.md:34`; `requirements.txt:7-8`, `Dockerfile:3`)

### B. Achados novos da reverificação do delta (R1-1 a R1-4, todos baixos)
Referência: `agentes/registro/PR-06/verificacao.md`, seção "Revisão 1 (delta)".
- R1-1 (baixa): `DIA_D` é lido com `pd.Timestamp`, que aceita `05/06/2023` (lido como 6 de maio), `today` e outros formatos sem aviso. Não há vazamento, porque o corte acompanha o dia lido, mas o dia previsto pode não ser o pedido. (`verificacao.md:91`; `scripts/job.py:85-88`)
- R1-2 (baixa): `DIA_D=NaT` não cai no tratamento de erro e gera `AttributeError` com traceback, contra a docstring do job. Falha fechada: o modelo não roda. (`verificacao.md:92`; `scripts/job.py:86-89`)
- R1-3 (baixa): a mensagem "KAGGLE_API_TOKEN não está definido" olha só o ambiente, mas `baixar_dados.sh` também lê o `.env`. Fora do Docker, com token inválido no `.env`, a mensagem engana. No Docker não acontece. (`verificacao.md:93`; `scripts/job.py:48`, `scripts/baixar_dados.sh:23-25`)
- R1-4 (baixa): (a) testes de "sem DIA_D" usam `delenv`, mas o compose passa `DIA_D=""`, caso sem teste; (b) `README.md:27` ainda diz que o job treina sem a condição de `DIA_D`, contradizendo a linha 37. (`verificacao.md:94`; `tests/app/test_job.py:112`, `README.md:27`)

### C. Achados do QA (DIA_D) e xfail estritos
Referência: `agentes/registro/PR-06/qa.md` (seção Achados) e `tests/funcionais/test_pr06_funcional.py:297` (marcador `_achado`, com `strict=True`) e a função `test_dia_d_formato_invalido_ou_ambiguo_falha_com_mensagem_e_nao_roda_o_modelo`.
- QA-1 (baixa) = mesmo tema de R1-1: `DIA_D=today` aceito em silêncio. Marcado como xfail estrito.
- QA-2 (baixa) = mesmo tema de R1-2: `DIA_D=NaT` com traceback. Marcado como xfail estrito.
- QA-3 (baixa): `DIA_D=05/06/2023`, `DIA_D=20230605` e `DIA_D=2023-05-10 15:30` aceitos sem aviso. Marcados como xfail estritos.
- São 5 xfail estritos ao todo (`today`, `NaT`, `05/06/2023`, `20230605`, `2023-05-10 15:30`). Quando o achado for corrigido, o `strict=True` faz o teste falhar, e a marca `xfail` deve ser removida. Verificado nesta auditoria: 57 passam, 5 xfail.
- QA-4 (informativo): o painel não valida chave única nem ordem do parquet; só o job valida, e o job é o único produtor. (`qa.md`, seção Achados, item 4)
- Os itens QA-1 a QA-3 são o mesmo conjunto de R1-1 e R1-2 e da pendência de DIA_D do item 10 da verificação. Vale tratá-los juntos, numa correção única.

### D. Não verificado: Docker (sem daemon e apt bloqueado)
Referência: `agentes/registro/PR-06/verificacao.md:55-57` e `agentes/registro/PR-06/qa.md` (critério "docker compose up do zero").
- A imagem original não constrói neste ambiente: o `apt-get` do `Dockerfile:6-8` falha porque `deb.debian.org` está bloqueado. A verificação 1 construiu só uma variante sem essa camada.
- `docker compose up` real do zero não foi verificado (nem com download do Kaggle, nem com token). A verificação 1 usou `--dry-run`.
- Download pelo `baixar_dados.sh` dentro do container não foi testado.
- O QA não subiu o Docker: o daemon estava inativo e o apt bloqueado. O critério de aceite "docker compose up do zero sobe job e painel" está PARCIAL.
- O PR body também registra isso em "Riscos conhecidos" e em "Notas para próximas tarefas": testar `docker compose up --build` completo numa máquina com rede aberta.
- A verificação registra que a imagem de teste (variante) mostrou `Config.User=app` e nenhum segredo nem dado na imagem. Isso vale só para a variante, não para a imagem final.
- Ao rodar `docker compose --dry-run up`, há um erro de pull do serviço `painel` antes do build (achado 3 da verificação 1, corrigido na revisão 1 com `pull_policy: never`, confirmado por `docker compose config`). O comportamento de `up --build` real não foi confirmado.

### E. Incidente: volume Docker apagado pelo verificador
Referência: `agentes/registro/PR-06/verificacao.md:59-60`, `agentes/evolucao-processo.md:35` (registrado na sessão principal, commit `4dc3b35`).
- Na verificação 1, o verificador apagou o volume `enefit-case_dados` do daemon local, que julgou ser resíduo do próprio dry-run. Ele continha `extraido/`, provavelmente os dados baixados em um teste anterior. Os dados do repositório em `data/` não foram tocados.
- O efeito é que um `docker compose up` neste ambiente precisa baixar de novo (cerca de 244 MB, com token).
- Proposta registrada em `evolucao-processo.md:35`: proibir no prompt do verificador comandos que apagam (`docker rm`, `docker volume rm`, `rm`) e restringir as ferramentas de Bash. Pendente de decisão humana.
- Nota: o auditor não alterou nada no Docker nem no registro de dados.

### F. Uso de IA: pendências do registro
- Sessão principal sem linha em `uso_ia_execucoes.csv` para o PR-06. A sessão principal fez o registro do incidente (commit `4dc3b35`) e o acompanhamento das etapas. O processo exige linha de cada execução de agente e diz que "nenhum uso de IA fica fora" do arquivo. A regra de reprovação automática cobre agentes, e o script não cobra a sessão principal (o PR-03 registrou a sessão principal no consolidado). Decisão humana: adicionar a linha da sessão principal antes do merge, ou aceitar a ausência. Se for considerada agente sem linha, o PR sai REPROVADO PELO PROCESSO.
- Todas as execuções do PR-06 têm `fonte = estimado`, sem tokens nem usd medidos. As colunas `pct_*` e `usd_*` do consolidado ficam vazias pelo mesmo motivo.
- Achado pré-existente, fora do PR-06: a linha de PR-02 em `agentes/registro/uso_ia.csv` tem 17 campos, e o cabeçalho tem 18. Não foi alterada aqui.

### G. Pendências de conteúdo para próximos PRs
- `src/modelo/` ainda não existe. O gancho foi testado só com um módulo falso. Se o modelo real não respeitar `ate`, o vazamento volta: o job passa o diretório bruto inteiro, e o corte depende do modelo cumpri-lo. O contrato também não diz se `ate` (meia-noite de D-2) vale para o dia D-2 inteiro. (`agentes/registro/PR-06/verificacao.md:115`)
- O painel lê 1,36 milhão de linhas em memória (PR body, "Riscos conhecidos"): é o limite do desenho atual.

## Descrição do programador
Colada da descrição do PR #10 (`gh api repos/polianacanassa/enefit-case/pulls/10 --jq .body`), depois da verificação, como pede o processo. A descrição ainda diz "Auditoria: pendente", que este relatório atende.

---

## Objetivo
`docker compose up` roda o pipeline do dia D e sobe o painel (tarefa: `agentes/registro/PR-06/tarefa.md`).

## O que mudou
- `scripts/job.py`: baixa os dados com `scripts/baixar_dados.sh` se faltar `train.csv` (sem token, mensagem clara pedindo `KAGGLE_API_TOKEN`, sem traceback); roda o tratamento `python -m dados.pipeline`; roda a linha de base de `src/validacao/` e grava `resultados/previsoes_baseline.parquet`; se `src/modelo/` existir **e** `DIA_D` estiver definido, chama `treinar(dados_dir, ate)` com `ate` = D-2 (calculado pelo job) e `prever(objeto, D)` e grava `previsoes_modelo.parquet`, com o formato validado por `validacao.formato`. Sem `DIA_D` o modelo não roda.
- `app/painel.py` e `app/dados_painel.py` (Streamlit): lê `resultados/previsoes_*.parquet`; filtros por condado, segmento, consumo/produção e período; previsto contra real; MAE e erro em euros com e sem a hora de 4.000 €/MWh (decisão 14); comparação modelo contra linha de base quando os dois existem. Sem `previsoes_*.parquet` mostra um aviso, e arquivo ilegível não derruba o painel.
- `Dockerfile` (usuário `app`, uid 10001, sem root), `.dockerignore` (deixa fora `.env`, `data/`, `resultados/`, `.git`), `docker-compose.yml` (`job` e `painel`, volumes nomeados, painel com `resultados` somente leitura e porta só em `127.0.0.1`).
- README: seção "Como rodar".
- `requirements.txt`: `streamlit`.
- Testes: `tests/app/` (lógica do painel, job, painel rodado com o `AppTest` do Streamlit) e `tests/test_docker_estatico.py` (sem root, sem segredo, `.dockerignore`, compose).

## Decisões e alternativas descartadas
- Imagem única para job e painel; o comando muda no compose.
- Volumes nomeados em vez de bind mounts: evita pasta criada como root na máquina do usuário.
- O painel sobe junto com o job (sem `depends_on` de conclusão) e mostra um aviso até haver resultados.
- O token do Kaggle entra só por variável de ambiente (`${KAGGLE_API_TOKEN:-}`), sem `env_file`: o `.env` não é copiado para dentro do container.
- Gráfico nativo do Streamlit em vez de plotly, para não somar dependência.
- O job roda o tratamento antes da linha de base (que lê o `train.csv` por conta própria), e uma falha do tratamento para o job com mensagem.
- O corte do treino do modelo (D-2) é calculado pelo job, não pelo modelo, e `DIA_D` é obrigatório para rodar o modelo: treinar com todo o histórico e prever dentro dele seria vazamento.

## Como testar localmente
```bash
python -m pytest -q
cp .env.example .env   # preencha KAGGLE_API_TOKEN
docker compose up --build   # painel em http://localhost:8501
```

## Riscos conhecidos
- A camada `apt-get` do Dockerfile (instala `curl` e `unzip`) e o download real pelo `baixar_dados.sh` dentro do container **não foram testados**: o ambiente de desenvolvimento bloqueia `deb.debian.org`. Foi testado com a imagem construída sem essa camada, com `train.csv` e preços reais copiados para o volume: o job terminou com código 0 (MAE 69,97 kWh, igual ao PR-03), e o painel ficou `healthy` e mostrou métricas e gráfico reais.
- Quem rodar em outra máquina precisa de rede para o `apt` e para o Kaggle.
- `src/modelo/` ainda não existe: o gancho foi testado só com um módulo falso.
- Rodei o job de verdade (tratamento + linha de base) sobre os dados reais fora do Docker: saiu com código 0.
- O painel lê 1,36 milhão de linhas em memória: cabe, mas é o limite do desenho atual.

## Código de terceiros (com links)
Nenhum. Dependência nova: `streamlit` (painel), justificada pela tarefa.

## Notas para próximas tarefas
- Testar o `docker compose up --build` completo (com `apt` e download) numa máquina com rede aberta.

Pendências da verificação (achados 5 a 10, sem correção neste PR):
- Os filtros e os limites de data do painel vêm da primeira fonte, não da selecionada.
- O MAE do painel mistura as janelas de escolha (J1–J4) e de avaliação (J5–J7) do lag; o número só da avaliação (73,22 kWh) não aparece.
- Um `previsoes_modelo.parquet` antigo sobrevive a uma falha do job, a gravação não é atômica e o cache do painel não tem limite.
- O código na imagem pertence ao usuário `app`, que pode alterá-lo dentro do container.
- `streamlit>=1.36` sem teto, imagem base sem digest e `pytest` na imagem final.
- `DIA_D` aceita mais do que AAAA-MM-DD: `05/06/2023` vira 6 de maio, `today` depende do relógio da máquina, `20230605` e `2023-05-10 15:30` passam sem aviso, e `NaT` cai com traceback (contradiz a docstring). Não há vazamento: o corte acompanha o dia lido. O QA marcou isso com 5 testes xfail estritos (`tests/funcionais/test_pr06_funcional.py`); ao corrigir, a marca deve sair. Sugestão: `date.fromisoformat`.
- A mensagem de "token não definido" olha só o ambiente, mas `baixar_dados.sh` também lê o `.env`; no Docker o compose passa o `.env` ao ambiente, então só afeta rodar fora do Docker.
- O caso `DIA_D=""` (o que o compose passa quando a variável não existe) é tratado, mas a linha 27 do README ainda não cita que o modelo precisa de `DIA_D`.
- O painel não valida chave única nem ordem do parquet; só o job valida, e ele é o único produtor.
- Não verificados: build da imagem original (apt bloqueado), download dentro do container e `docker compose up` do zero.

## Processo
Verificação 1: aprovado com ressalvas (1 alto, 1 médio, 8 baixos). Revisão 1 corrigiu os achados 1 a 4, cada um com teste de regressão. Reverificação do delta: aprovado com ressalvas (4 achados novos, baixos, listados acima). QA: aprovado com ressalvas (achados baixos de `DIA_D`; Docker não verificado, por falta de daemon e do apt no ambiente). Auditoria: pendente.

https://claude.ai/code/session_01Afg293XAxfVdS67fbGbzNC

---
_Generated by [Claude Code](https://claude.ai/code)_

## Uso de IA
Linha de `agentes/registro/uso_ia.csv` (PR-06):
```
PR-06,PR-06,APROVADO PELO PROCESSO,alta,"alta: define o contrato do modelo com corte temporal (D-2), que era alto na verificacao 1 e foi corrigido na revisao 1; e mexe no manejo do token do Kaggle (segredo)",20,1742,1,,,,,,,,,"Consolidado de uso_ia_execucoes.csv (frente PR-06): programador 2 (inicial 2026-12-20 e revisao 1), verificador 2 (verificacao 1 e reverificacao do delta), qa 1, auditor 1 (esta). Sessao principal: sem linha (commit 4dc3b35 registra o incidente em evolucao-processo.md); pendente de decisao humana. Todas as execucoes estao como estimado, sem tokens nem usd medidos: pct_* e usd_* ficam vazios. escopo = git diff --shortstat origin/main...HEAD (20 arquivos, +1742 -0; inclui tests/funcionais/test_pr06_funcional.py, isento). revisoes = 1 (revisao do programador que corrigiu os achados 1 a 4). Verificacao 1 e delta sairam aprovado com ressalvas, sem reprovacao"
```

Linhas de `agentes/registro/uso_ia_execucoes.csv` (frente PR-06): 5 existentes (programador inicial, verificador 1, programador revisão 1, verificador delta, qa) mais a do auditor (esta).

## Veredito do auditor
APROVADO PELO PROCESSO. O script passou em 7 de 7 checagens, e o PR pode ser fechado pelo processo. Este relatório não aprova o merge. Antes do portão humano, decidir o item F (linha da sessão principal) e o item D (Docker não verificado, que o critério de aceite do PR exige).
