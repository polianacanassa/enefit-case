# Verificação — PR-06

Veredito: APROVADO COM RESSALVAS

HEAD verificado: `5ec61237da6f019d222af9892b4cd7498eb9e986` (`claude/amazing-mendel-r5030k`, igual a `origin/claude/amazing-mendel-r5030k`), depois de `git fetch origin`.
Base: `origin/main` = `d4b9e55638ec43c1b4118abecab5c157c2d9d86c`, contida no HEAD. Diff: 16 arquivos, +724 linhas, 7 commits.
Entrada: o diff, `agentes/registro/PR-06/tarefa.md`, `hipoteses/decisoes.md` (decisão 14), `resultados/FORMATO.md`. A descrição do PR não foi lida.

## O que rodei

- `pytest -q` (suíte toda): 463 passaram, 22 pulados, 3 xfail. Os pulos são de `tests/test_dados_integracao.py`, que pede `data/processado` e não tem relação com este PR. Os testes do PR (`tests/app`, `tests/test_docker_estatico.py`) dão 27 de 27.
- O painel no `AppTest` do Streamlit sobre o `resultados/previsoes_baseline.parquet` **real** abre sem exceção. As métricas batem com `baseline_metricas.json` (lag 168 h): n = 1.362.340, MAE 69,9694 kWh, erro total 15.202.621,01 €, erro sem pico 15.170.423,78 €, n_sem_preco 2.990. A legenda das 2.990 linhas sem preço aparece. Isso cumpre a decisão 14 (com e sem a hora de 4.000 €/MWh, preço < 4.000, mesma regra de `src/validacao/metricas.py:35`).
- `bandit` sobre `app/` e `scripts/job.py`: só B404, B603 e B607 (baixos) no `subprocess` de `job.py:35`. Nos testes, só B101 (assert). Nada médio nem alto.
- `pip-audit -r requirements.txt`: "No known vulnerabilities found".
- Docker. Não havia daemon, então subi um `dockerd` local só para o build. A imagem **original** não constrói neste ambiente: o `apt-get` do `Dockerfile:6-8` falha com "Could not resolve 'deb.debian.org'". Construí uma variante no scratchpad, igual ao `Dockerfile` do PR sem a camada do apt, com a CA do proxy passada como build secret só para o `pip`. Nessa variante:
  - `Config.User=app` e `id` = `uid=10001(app)`. O `Env` não tem token. Não há `.env`, `*.csv`, `*.parquet` nem `kaggle.json` fora do `site-packages`. Na imagem só entram `src/`, `app/`, `scripts/` e `requirements.txt`.
  - O job no container (`--network none`, `data/` montado só para leitura) roda a linha de base real em cerca de 26 s e grava `previsoes_baseline.parquet` e `baseline_metricas.json` como uid 10001.
  - O painel no container (`--network none`) responde `ok` em `/_stcore/health`.
  - `docker compose config` publica o painel só em `127.0.0.1:8501`, e o volume `resultados` entra `read_only: true` no painel.
- `git log -p origin/main..HEAD` sem padrões de segredo (`KGAT_`, hex de 32, `ghp_`, `sk-`, `postgres://`, `password=`). `.gitignore` não mudou (`data/` e `.env` continuam).

## Achados
| # | Severidade | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| 1 | alta | A — vazamento temporal | `scripts/job.py:7-8`, `scripts/job.py:60-63`; `README.md:28` e `README.md:95` | O contrato do modelo convida ao vazamento. `modelo.treinar(dados_dir)` não recebe data de corte e treina com tudo o que está em `dados_dir`. Depois vem `prever(objeto, dia)`. O formato exige `real_kwh` preenchido, então D é sempre um dia que já está no histórico, e o modelo treina com o alvo do próprio D. Sem `DIA_D`, o job prevê "o período de validação" depois de treinar com tudo, ou seja, dentro da amostra. O painel põe esse resultado lado a lado com a linha de base, que é honesta (lag de 168 h), e a comparação sai enviesada a favor do modelo. Hoje não existe `src/modelo/` e nenhum número vazado é produzido. Por isso a severidade é alta e não crítica. | `src/validacao/formato.py:52-53` rejeita `real_kwh` nulo. `job.py:60` faz `treinado = modelo.treinar(str(dados_dir))` sem `dia`. O exemplo do README, `DIA_D=2023-05-31`, é o último dia do `train.csv` (`data.max()` do parquet real = 2023-05-31). `app/painel.py:75-77` mostra a comparação. A tabela do `CLAUDE.md` pede validação temporal que simule o relógio (alvo até D-2). |
| 2 | média | A — afirmação sem evidência / escopo | `scripts/job.py:5`, `scripts/job.py:78-79`; `README.md:28` | O item 1 da tarefa pede "→ tratamento de `src/dados/` →", e o job não executa o tratamento. `src/dados/` já existe em `origin/main`, com `dados.pipeline.main` (`src/dados/pipeline.py:84`). O job só registra no log que encontrou o pacote. O log afirma "o tratamento é aplicado por quem consome os dados tratados", mas nada no job consome dados tratados: a linha de base lê o `train.csv` bruto. O README diz "Quando `src/dados/` existir, o job o detecta", mas o pacote já existe. | Saída do job no container: `[job] src/dados/ encontrado (o tratamento é aplicado por quem consome os dados tratados)` e, em seguida, só a linha de base. Nenhum `data/processado` é gerado. `git ls-tree origin/main` lista `src/dados/pipeline.py`. |
| 3 | baixa | B — dependências e imagem | `docker-compose.yml:18-19` | O serviço `painel` usa `image: enefit-case` sem `build:` e sem `pull_policy: never`. O Compose tenta baixar `docker.io/library/enefit-case` do registro antes de usar a imagem construída pelo `job`. O namespace `library` é só de imagens oficiais, então o risco de cadeia de suprimentos é teórico. Na prática, o `up` gera um erro de pull que confunde quem roda. | `docker compose --dry-run up -d`: "Image enefit-case Error errors: denied: requested access to the resource is denied / unauthorized: authentication required", e só depois "Image enefit-case Building". |
| 4 | baixa | B — sem variável de ambiente, mensagem clara | `scripts/job.py:33-35`; `docker-compose.yml:9` | Sem `KAGGLE_API_TOKEN` (o padrão do compose é vazio), o job chama `baixar_dados.sh`. O script imprime "seguindo sem cabeçalho (o proxy da nuvem autentica)", o que não vale no Docker local, e o curl falha com 401. O job então cai com o traceback de `CalledProcessError`. O sistema para e não expõe segredo, mas a mensagem não diz "defina KAGGLE_API_TOKEN no .env". | Leitura de `scripts/baixar_dados.sh:38-41` (`--fail`) e de `job.py:35` (`check=True`, sem tratar o erro). Não testei em execução: a variante da imagem não tem curl e não fiz chamada ao Kaggle. |
| 5 | baixa | A — cálculos e configuração | `scripts/job.py:10`, `scripts/job.py:69`, `scripts/job.py:35-37` | `DADOS_DIR` é documentado como configurável, mas `baixar_dados.sh` grava sempre em `$RAIZ/data/extraido`. Com `DADOS_DIR` diferente, o job baixa 244 MB para outro lugar e depois falha com `RuntimeError("download terminou, mas ... train.csv não existe")`. No Docker padrão os dois caminhos coincidem (`/app/data/extraido`). | `scripts/baixar_dados.sh`: `DESTINO="$RAIZ/data/extraido"`, que ignora `DADOS_DIR`. |
| 6 | baixa | A — cálculos (painel) | `app/painel.py:39`, `app/painel.py:44-52` | As opções de condado e segmento e os limites de data vêm da primeira fonte em ordem alfabética (`baseline`), não da fonte selecionada. Linhas do `modelo` fora do período ou dos condados da linha de base, como um D depois de 2023-05-31 ou unidades novas, ficam inalcançáveis. O painel mostra "Nenhuma linha" ou métricas parciais sem avisar. | `base = next(iter(dfs.values()))`, depois `max_value=dmax` de `base`. `filtrar` usa `data <= fim`. |
| 7 | baixa | A — afirmações / validação | `app/painel.py:58-64` | O MAE e o erro em euros da linha de base no painel cobrem J1 a J7, incluindo J1 a J4, usadas para escolher o lag (`resultados/FORMATO.md`, item "O arquivo traz só a linha de base escolhida"). O painel não separa escolha e avaliação. O número fora da escolha (`mae_kwh_avaliacao`, 73,22 kWh) não aparece. O efeito é pequeno (a escolha é entre dois lags), mas a comparação com o modelo deveria usar só a avaliação. | Saída do job: escolha {168: 67,62}, avaliação {168: 73,22}. O painel mostra 69,97, a mistura das duas. |
| 8 | baixa | A — resultados velhos | `scripts/job.py:83-86`; `app/painel.py:29-35` | Se `rodar_modelo` falhar numa nova execução, ou se `src/modelo/` deixar de existir, o `previsoes_modelo.parquet` antigo fica no volume ao lado da linha de base nova. O painel o compara sem mostrar data de geração. `gravar` escreve direto no destino, sem gravação atômica. O `st.cache_data` sem `max_entries` guarda uma cópia (cerca de 100 MB) por `mtime` a cada nova execução do job. | O código não apaga nem marca resultados antigos. `_ler(caminho, mtime)` com `@st.cache_data` sem limite. |
| 9 | baixa | B — Docker | `Dockerfile:18-20` | `COPY --chown=app:app` deixa o código (`src/`, `app/`, `scripts/`) gravável pelo usuário que roda o container. O código poderia pertencer ao root e ficar só para leitura. Só `data/` e `resultados/` precisam ser do `app`. | `ls -la /app` na variante: `app`, `scripts` e `src` com dono `app app`. |
| 10 | baixa | B — dependências | `requirements.txt:7-8`; `Dockerfile:3` | `streamlit>=1.36` sem teto, e `python:3.12-slim` sem digest. Builds em datas diferentes geram imagens diferentes. O `pytest` (de `requirements.txt`, linha que já existia) vai para a imagem de execução. A imagem da variante tem 861 MB em disco. A dependência nova (streamlit) tem origem conhecida (PyPI) e se justifica pelo escopo. O `pip-audit` não acusa nada. | Instalado na variante: streamlit 1.68.0, pyarrow 26.0.1, pytest 9.2.0. |

Pontos conferidos sem achado:
- Leitura de parquet: `pyarrow>=15`, acima da correção da CVE-2023-47248, que saiu na 14.0.1.
- Caminhos: o painel lista só `previsoes_*.parquet` de uma pasta fixa (`RESULTADOS_DIR`, definida por quem opera). A fonte escolhida no `selectbox` é chave desse dicionário, então nenhum caminho vem do usuário.
- Erro de leitura: o painel mostra só o nome da exceção, sem detalhes nem caminho interno além da pasta.
- `subprocess`: argv fixo, sem `shell=True` e sem entrada externa.
- O token não vai para o painel (só para o `job`), não há `env_file` e o `.env` fica fora do contexto de build (`.dockerignore`).
- Unidades: o painel só soma `erro_eur`, que já está em €, calculado como |kWh| × €/MWh ÷ 1000 e conferido por `validar_formato`. A fixture dos testes usa a mesma conversão.
- `comparar` usa só as linhas em comum, como pede o `FORMATO.md`.

## Itens do checklist não aplicáveis
- A — vazamento na validação (normalização, encoding, seleção feitos com dados da validação): o PR não treina nada. A linha de base é a do PR-03, sem mudança. O risco futuro está no achado 1.
- A — junções: o PR não faz junção de bases. A única operação parecida é a interseção de chaves em `comparar`, com chave única garantida por `validar_formato`.
- A — tratamentos (descarte, truncamento, imputação): o PR não introduz nenhum.
- B — SQL parametrizado e usuário somente leitura no banco: não há banco nem SQL (Neon fora do escopo). O painel monta `resultados` com `:ro`.
- B — API: fora do escopo.
- B — workflows do GitHub Actions: o diff não tem nenhum.
- B — `.claude/agents/`: o diff não mexe.

## O que não consegui verificar e por quê
- **Build da imagem original:** o `apt-get` (camada de `curl`, `unzip` e `ca-certificates`) falha por DNS bloqueado para `deb.debian.org`. O resto foi verificado numa variante sem essa camada. Por isso não verifiquei o download pelo `baixar_dados.sh` dentro do container nem o comportamento real sem token ou com token inválido (achado 4).
- **`docker compose up` real do zero**, com download do Kaggle: sem token e sem saída para `deb.debian.org`. Usei `--dry-run` e rodei os dois containers à mão.
- **Comportamento do Compose v5.7.1 diante do erro de pull do achado 3 num `up --build` real:** no dry-run ele seguiu para o build, mas não confirmei fora do dry-run.

## Incidente durante a verificação
O `docker volume ls` do daemon local mostrava um volume `enefit-case_dados`, criado às 2026-12-20T23:11:37Z, antes desta verificação. Eu o tomei por resíduo do meu dry-run e o **removi** (`docker volume rm`). Ele continha `extraido/`, provavelmente os dados baixados num teste anterior. Os dados do repositório em `/home/user/enefit-case/data/` não foram tocados. O efeito é que o próximo `docker compose up` neste ambiente vai precisar baixar de novo (cerca de 244 MB, com token). Também removi a imagem de teste que eu construí e parei o `dockerd` que eu subi.

---

## Revisão 1 (delta)

Escopo: só o diff da correção, `git diff 552d8a6..40f6b83` (7 arquivos, +218/−33). HEAD verificado: `40f6b83ec530c791831800f733075841736946ca`. Depois de `git fetch origin`, `origin/claude/amazing-mendel-r5030k` aponta para o mesmo commit. Achados 5 a 10 da rodada anterior: fora do escopo, por decisão do dono. Não li a descrição do PR nem o raciocínio de quem implementou.

Veredito: APROVADO COM RESSALVAS (nenhum achado crítico, alto ou médio; 4 baixos).

### O que rodei
- `pytest -q -p no:cacheprovider` no checkout: 475 passed, 22 skipped, 3 xfailed (214 s).
- Testes de regressão contra o código antigo. Extraí `552d8a6` com `git archive` para o scratchpad, troquei só `tests/app/test_job.py` e `tests/test_docker_estatico.py` pelas versões de `40f6b83` e rodei: 16 falham (todos os `test_regressao_*` e os 4 testes antigos que foram adaptados ao contrato novo) e 10 passam. Cada um dos quatro achados tem pelo menos um teste que falha sem a correção.
- Job de ponta a ponta com os dados reais, sem modelo e com saídas só no scratchpad (`PROCESSADO_DIR` e `RESULTADOS_DIR`): rc=0 em 48 s. Log: tratamento → linha de base → "src/modelo/ ainda não existe". Gerou os 10 parquets e o `contagens.json` do `dados.pipeline` (203 MB) e também `previsoes_baseline.parquet`.
- Download que falha, simulado numa cópia em `git archive 40f6b83` no scratchpad, com um `curl` falso que sai com 22/401 (nenhuma chamada ao Kaggle). Sem token: `[job] ERRO: o download dos dados falhou e KAGGLE_API_TOKEN não está definido. Defina o token no .env (veja .env.example) ...`, rc=1, sem traceback. Com token: "mesmo com KAGGLE_API_TOKEN definido", rc=1. `DADOS_DIR=/x/y`: erro claro, rc=1.
- `docker compose config`: o serviço `painel` sai com `pull_policy: never`. Não construí imagem nem subi serviço.
- `bandit -q scripts/job.py`: 4 baixos, B404/B603/B607. O B603 novo (`job.py:66`) tem argv em lista, sem shell e com `sys.executable`. `pip-audit -r requirements.txt`: "No known vulnerabilities found". Nenhuma dependência nova.

### Os quatro achados

| Achado anterior | Resolvido? | Evidência | Teste de regressão que falha sem a correção |
|---|---|---|---|
| 1 (alta): contrato sem corte temporal | Sim | `job.py:85-93`: `ate = ultimo_alvo_disponivel(d)` (D-2, `janelas.py:36`) e `modelo.treinar(str(dados_dir), ate)`. `job.py:116-121`: sem `DIA_D`, o modelo não roda. O corte é calculado pelo job, não pelo modelo. Com o exemplo do README (`DIA_D=2023-05-31`), o treino vai até 2023-05-29. | `test_regressao_1_modelo_treina_so_ate_d_menos_2` (3 datas, incluindo virada de mês e de ano), `test_regressao_1_sem_dia_d_o_modelo_nao_roda`, `..._com_dia_d_o_modelo_roda_depois_da_baseline` e `..._dia_d_invalido_da_erro_claro` |
| 2 (média): tratamento não executado | Sim | `job.py:62-67`: roda `[sys.executable, "-m", "dados.pipeline", "--entrada", ..., "--saida", ...]` com `PYTHONPATH=RAIZ/src`. Se o código de saída não for 0, o job para antes da linha de base. Executado de verdade com os dados reais (veja acima). A afirmação antiga do log saiu. | `test_regressao_2_o_job_roda_o_pipeline_de_dados_e_nao_so_checa`, `..._o_pipeline_roda_antes_da_baseline` e `..._falha_do_pipeline_para_o_job_com_mensagem` |
| 3 (baixa): `pull_policy` do painel | Sim | `docker-compose.yml:20`, confirmado por `docker compose config` | `test_regressao_3_painel_nunca_tenta_baixar_a_imagem_do_docker_hub` |
| 4 (baixa): sem token, traceback | Sim | `job.py:45-55` e `job.py:125-131`: `ErroJob` vira `[job] ERRO: ...` em stderr com código 1. Confirmado na simulação acima. | `test_regressao_4_sem_token_a_mensagem_pede_o_token_e_nao_ha_traceback` e `..._com_token_invalido_a_mensagem_e_outra` |

### Achados do delta

| # | Severidade | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| R1-1 | baixa | A: vazamento temporal / B: entrada validada | `scripts/job.py:85-88` | `DIA_D` é lido com `pd.Timestamp(dia)`, que aceita mais formatos que o AAAA-MM-DD da mensagem. Data com barras sai no padrão americano: `05/06/2023` vira 6 de maio, não 5 de junho, e o job treina e prevê outro dia sem avisar. `today`/`now` também passam. Não há vazamento, porque o corte acompanha o dia lido, mas o dia previsto pode não ser o que o usuário pediu. | Executado: `rodar_modelo(..., "05/06/2023")` chamou `treinar` com `ate 2023-05-04`. `"today"` deu `ate 2026-12-19`. |
| R1-2 | baixa | B: sem variável, mensagem clara | `scripts/job.py:86-89` | `DIA_D=NaT` (ou `nat`) não cai no `except ValueError`. `pd.Timestamp("NaT")` devolve NaT sem exceção, e `ultimo_alvo_disponivel` quebra com `AttributeError` e traceback, contra a docstring ("Erros esperados saem como mensagem e código 1, sem traceback"). Falha fechada: o modelo não é chamado, então não há vazamento. | Executado: `rodar_modelo(..., "NaT")` → `AttributeError: 'NaTType' object has no attribute 'normalize'`. |
| R1-3 | baixa | B: sem variável, mensagem clara | `scripts/job.py:48` | Para dizer "KAGGLE_API_TOKEN não está definido", o job olha só `os.environ`, mas `baixar_dados.sh:23-25` também lê o token do `.env` da raiz. Fora do Docker, com um token inválido no `.env`, a mensagem diz que o token não está definido e manda defini-lo no `.env`, onde ele já está. No Docker o compose injeta o `.env` no ambiente, então o caso não acontece. | Simulado numa cópia com `.env` contendo `KAGGLE_API_TOKEN=invalido`, sem a variável no ambiente: saiu "falhou e KAGGLE_API_TOKEN não está definido". |
| R1-4 | baixa | A: afirmações / cobertura | `tests/app/test_job.py:112`; `README.md:27` | (a) Os testes de "sem DIA_D" removem a variável (`delenv`), mas o caminho real do compose é `DIA_D=""` (`docker-compose.yml:11`, `${DIA_D:-}`). O código trata os dois casos (`not os.environ.get`, `job.py:118`), mas o string vazio não tem teste. (b) `README.md:27` ainda diz "Quando `src/modelo/` existir, o job também treina e prevê", sem a condição `DIA_D`. A linha 37 corrige, mas as duas frases se contradizem. | Leitura do teste e do README. Para (a), `docker compose config` mostra `DIA_D: ""` no job quando a variável não está definida. |

Sem regressões nos outros pontos pedidos:
- Vazamento temporal: o corte é D-2 e é calculado fora do modelo. Sem `DIA_D`, o modelo não roda.
- Caminhos: no Docker, `RAIZ=/app` e `DADOS_DIR=/app/data/extraido`, então a guarda nova de `baixar` (`job.py:43-44`) passa. `data/processado` cai no volume `dados`, do usuário `app`.
- subprocess: `sys.executable`, argv em lista, sem shell, env herdado com `PYTHONPATH` explícito.
- Tratamento de erro: só `ErroJob` é capturada em `main`. Qualquer outra exceção (do modelo, de `validar_formato`, `RuntimeError` da linha de base) continua derrubando o job com código diferente de 0. Nada é engolido.
- Segurança: nenhum segredo no diff, e a mensagem de erro não ecoa o token. `.env` e `data/` seguem ignorados (`git check-ignore`).

### Cobertura do checklist para o delta
- A, vazamento temporal: verificado (achado 1 resolvido; R1-1 e R1-2 sem vazamento).
- A, junções, cálculos de métricas e unidades: não aplicável. O delta não mexe em junção, métrica nem conversão.
- A, vazamento na validação: não aplicável (sem ajuste de validação no delta).
- A, afirmações sem evidência: docstring de `job.py` contra o comportamento (R1-2), README (R1-4b), log antigo removido.
- A, tratamentos: o delta só passa a executar o `dados.pipeline` existente, sem tratamento novo.
- B, segredos, `.gitignore`, mensagem sem variável, subprocess/comandos, dependências, Docker (`pull_policy`), bandit e pip-audit: verificados.
- B, SQL, API, usuário somente leitura no banco, `.claude/agents/`, GitHub Actions: não aplicáveis. O delta não toca nesses itens.
- B, caminhos vindos de entrada: `DADOS_DIR`/`PROCESSADO_DIR` vêm do operador, não do usuário do painel. A guarda nova restringe o download ao destino fixo.

### O que não consegui verificar e por quê
- Build da imagem e `docker compose up` de ponta a ponta com o delta. Não construí nem subi serviços, por causa da regra de somente leitura desta execução. Na rodada anterior, o apt do Dockerfile falhou (deb.debian.org bloqueado). O delta não mexe no Dockerfile.
- Se um `src/modelo/` real respeita `ate`. O pacote não existe. O job passa o diretório bruto inteiro, e o corte depende de o modelo cumpri-lo. O contrato também não diz se `ate` (meia-noite de D-2) vale para o dia D-2 inteiro ou só até aquele instante.
- Download real do Kaggle. Simulei com um `curl` falso, sem rede.
