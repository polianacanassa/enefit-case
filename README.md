# Case Enefit — previsão de consumo e geração de prosumidores

Case técnico para a vaga de Cientista de Dados Sênior na Soul Technology, a partir da competição
"Enefit – Predict Energy Behavior of Prosumers" (Kaggle).

A pergunta: prever, hora a hora, quanto os clientes prosumidores (com painéis solares) vão consumir e injetar na rede
no dia seguinte, com a previsão feita às 11h da véspera. Quando a previsão erra, a empresa paga o desbalanço. As regras
do projeto estão em `CLAUDE.md`, incluindo o relógio dos dados (para prever o dia D só existe o que estava disponível
às 11h de D-1).

**Estado do projeto.** Entregues e no `main`: ferramentas do processo (PR-01), tratamento das bases (PR-02),
validação temporal e linha de base (PR-03), modelo (PR-04), análises de negócio (PR-05) e job + painel em Docker
(PR-06). O modelo erra 49,28 kWh por linha contra 69,97 da linha de base e 10,92 milhões de euros contra 15,20 milhões
(`docs/modelo.md`): ver a seção [Resultado do modelo](#resultado-do-modelo). Seguem pendentes a seção g de
`analises/negocio.md` e as limitações listadas ali.

Onde está a história do projeto: [`DIARIO.md`](DIARIO.md) (por base de dados, com o que deu errado e foi corrigido).

## Dados

Os dados não estão neste repositório: as regras da competição proíbem redistribuí-los, e os arquivos não cabem no
GitHub. Eles ficam em `data/` (no `.gitignore`) e entram por `scripts/baixar_dados.sh` (baixa o zip, cerca de 244 MB,
para `data/raw/` e descompacta em `data/extraido/`) ou à mão. O Neon, quando for usado, guarda só resultados e agregados,
nunca a base bruta (`CLAUDE.md`); **nenhuma parte do código atual conecta a um banco**.

## Como rodar do zero

### a) Local, com Docker (`docker compose up --build`)

Requer Docker com Compose, rede aberta e um token da API do Kaggle (Kaggle > Settings > API).

```bash
git clone https://github.com/polianacanassa/enefit-case.git
cd enefit-case
cp .env.example .env        # o .env fica fora do Git
# edite o .env e preencha KAGGLE_API_TOKEN
docker compose up --build
```

- O serviço `job` baixa os dados (só se `train.csv` ainda não estiver no volume `dados`), roda o tratamento
  (`python -m dados.pipeline`, de `data/extraido` para `data/processado`), roda a linha de base de `src/validacao/` e
  grava `resultados/previsoes_baseline.parquet` (`scripts/job.py`). O job real, ponta a ponta e com os dados já
  presentes, levou 48 s na verificação do PR-06 (`agentes/registro/uso_ia_execucoes.csv`, linha da reverificação do
  PR-06). Esse tempo é sem o modelo. Com `DIA_D` definido, o job ainda treina o modelo até D-2, prevê o dia D e grava
  `resultados/previsoes_modelo.parquet`; no total levou de 1,5 a 2 min, com pico de 2,8 GB de memória (PR-07, fora do
  Docker, 4 núcleos).
- O serviço `painel` só sobe depois que o `job` termina sem erro, em <http://localhost:8501>. Se o job falhar, o painel
  não sobe: veja o motivo em `docker compose logs job`. Filtros por condado, segmento, consumo/produção e período; previsto contra real; MAE e erro em
  euros, com e sem a hora de 4.000 €/MWh (decisão 14 de `hipoteses/decisoes.md`); comparação entre modelo e linha de
  base quando os dois existirem.
- O token entra só por variável de ambiente (no `.env`, lido pelo Compose, ou no ambiente do seu shell). Ele não vai
  para a imagem, e o `.dockerignore` deixa de fora `.env`, `data/` e `resultados/`.
- Os containers rodam sem root (usuário `app`, uid 10001). Dados e resultados ficam em volumes nomeados (`dados` e
  `resultados`). `docker compose down -v` apaga os volumes.
- Para refazer só o job: `docker compose run --rm job`. Para rodar também o modelo: `DIA_D=2023-05-30 docker compose up
  --build` (ou `DIA_D=2023-05-30 docker compose run --rm job`). Com os dados da competição, `DIA_D` vai de 04/09/2021 a
  31/05/2023 (o dia 31/05 só tem preço na primeira hora, então quase não há erro em euros). O caminho com o modelo
  dentro do Docker ainda não foi testado do zero. Sem `DIA_D` o modelo não roda: o corte do treino (D-2) é calculado
  pelo job a partir do dia pedido. Cada rodada do job apaga o `previsoes_modelo.parquet` anterior.
- O painel só é publicado em `127.0.0.1`. Para expor na rede, troque a porta no `docker-compose.yml`.

**Verificado do zero.** Em 20/12 a responsável rodou `docker compose up --build` do zero no GitHub Codespaces, com o
secret `KAGGLE_API_TOKEN`: o job terminou e o painel abriu na porta 8501 com a linha de base (ver a seção c e
`agentes/registro/final/teste-docker.md`). Esse teste foi feito fora da sessão de agentes. Durante o PR-06 o ambiente dos
agentes não tinha daemon do Docker e bloqueava `deb.debian.org`, e só uma variante da imagem sem a camada `apt` foi
testada ali (`agentes/registro/PR-06/relatorio.md`, itens D e E).

### b) Sem Docker

```bash
pip install -r requirements.txt
export KAGGLE_API_TOKEN=...        # ou use o .env
PYTHONPATH=src python scripts/job.py
PYTHONPATH=src streamlit run app/painel.py     # painel em http://localhost:8501
```

O Dockerfile usa `python:3.12-slim`. O `scripts/baixar_dados.sh` precisa de `curl`, e de `unzip` ou `python3`.

### c) GitHub Codespaces (secret `KAGGLE_API_TOKEN`)

Este caminho foi **testado do zero em 20/12**, pela responsável, fora da sessão de agentes: `docker compose up --build`
num Codespace, com o secret `KAGGLE_API_TOKEN`. O job terminou e o painel abriu na porta 8501 com a linha de base
(MAE de 69,97 kWh, erro de 15.202.621 € e 1.362.340 linhas). O registro está em
[`agentes/registro/final/teste-docker.md`](agentes/registro/final/teste-docker.md). O repositório não tem
`.devcontainer/` (nem `.github/`): vale a imagem padrão do Codespaces.

1. Em GitHub > Settings > Codespaces > Secrets, crie o secret `KAGGLE_API_TOKEN` com o token do Kaggle e dê acesso a este
   repositório. Secrets do Codespaces chegam como variáveis de ambiente do terminal, que é o que `scripts/baixar_dados.sh`,
   `scripts/job.py` e o `docker-compose.yml` leem (`KAGGLE_API_TOKEN`); não é preciso `.env`.
2. Abra um Codespace sobre o repositório.
3. No terminal: `docker compose up --build`.
4. O Codespaces encaminha a porta 8501: abra o painel por ela, depois que o job terminar (o painel só sobe quando o job
   termina sem erro).

A frase do `baixar_dados.sh` "na nuvem, o proxy da sessão autentica" refere-se ao ambiente em que os agentes
trabalharam, não ao Codespaces: no Codespaces, use o secret.

### Rodar só uma parte

```bash
PYTHONPATH=src python -m dados.pipeline --entrada data/extraido --saida data/processado      # tratamento (~20 s, docs/tratamento.md)
PYTHONPATH=src python -m validacao.executar --dados data/extraido --saida resultados         # linha de base (resultados/FORMATO.md)
python -I analises/gerar_analises.py data/extraido analises                                  # figuras e números das análises de negócio
```

Os scripts de teste de hipótese estão em `hipoteses/scripts/`. Os de nível B (H03, H04, H11, H12, H22, H24) usam
`comum_nivel_b.py` e LightGBM/scikit-learn, que **não estão** em `requirements.txt` (o explorador os instalou num
ambiente virtual fora do repositório; `hipoteses/resultados/H10-normalizar-alvo-capacidade.md`, desvios do desenho).

## Variáveis de ambiente

Nenhum segredo vai no código. O `.env` está no `.gitignore`; o `.env.example` só documenta.

| Variável | Quem lê | Padrão | Para quê |
|---|---|---|---|
| `KAGGLE_API_TOKEN` | `scripts/baixar_dados.sh`, `scripts/job.py`, `docker-compose.yml` | vazio | Token da API do Kaggle, enviado como `Authorization: Bearer`. O script lê do ambiente ou da linha `KAGGLE_API_TOKEN=valor` do `.env` da raiz (formato restrito: sem `export`, sem recuo, sem comentário na mesma linha). Sem token e sem proxy autenticado, o download falha com mensagem clara. |
| `DIA_D` | `scripts/job.py`, `docker-compose.yml` | vazio | Dia a prever (`AAAA-MM-DD`). Só serve para o modelo; sem ele o modelo não roda. |
| `DADOS_DIR` | `scripts/job.py` | `data/extraido` (`/app/data/extraido` no Docker) | Onde estão os CSVs brutos. O download grava sempre em `data/extraido`. |
| `PROCESSADO_DIR` | `scripts/job.py` | `data/processado` | Saída do tratamento (Parquet). |
| `RESULTADOS_DIR` | `scripts/job.py`, `app/painel.py` | `resultados` (`/app/resultados` no Docker) | Onde ficam os `previsoes_*.parquet`. |
| `PYTHONPATH` | Dockerfile (`/app/src`) | — | Nos comandos fora do Docker, use `PYTHONPATH=src`. |

Credenciais do Neon, previstas no `CLAUDE.md`, não são lidas por nenhum código atual.

## Estrutura do repositório

```
CLAUDE.md                regras do projeto (problema, relógio dos dados, portões, uso de IA)
README.md, DIARIO.md     esta página e o diário de bordo por base de dados
.claude/agents/          prompts dos 7 agentes (pesquisador, explorador-testador, programador, verificador, qa, auditor, redator)
src/
  enefit/                alinhamento de hora dos preços (+1 h; H27)           [tratamento de preços]
  dados/                 leitura e tratamento das bases; disponivel_para(D)    [PR-02]
  validacao/             janelas temporais, linha de base, métricas, formato   [PR-03]
app/                     painel Streamlit (painel.py, dados_painel.py)         [PR-06]
scripts/                 baixar_dados.sh, job.py (job do dia D), auditar_pr.py [PR-01, PR-06]
tests/                   testes do código; tests/funcionais/ são do QA; tests/app/, tests/validacao/
hipoteses/               HNN-nome.md (27 hipóteses), conciliacao.md, decisoes.md
  resultados/            um arquivo por hipótese testada (19), com veredito e critério
  scripts/               o script de cada teste (e comum_nivel_b.py)
analises/                negocio.md, gerar_analises.py, calculos.py, figuras/, numeros_calculados.json [PR-05]
docs/
  fase-0/                pré-exploração (fase-0.md) e como foi executada
  tratamento.md          tratamento das bases e o que está disponível às 11h de D-1
  tratamento-precos.md   alinhamento de hora dos preços
  modelo.md              modelo LightGBM, resultados contra a linha de base, H01 com e sem fuso [PR-04]
agentes/
  processo.md            fluxo de hipótese e de PR, tabela de uso de IA, modelos por papel
  evolucao-processo.md   o que o processo revelou sobre si mesmo
  registro/              PR-NN/ (tarefa, verificacao, qa, relatorio), uso_ia_execucoes.csv, uso_ia.csv
resultados/              FORMATO.md e baseline_metricas.json (versionados); previsoes_*.parquet ficam fora do Git
Dockerfile, docker-compose.yml, .dockerignore, .env.example, requirements*.txt, pytest.ini
```

`data/` (CSVs, `processado/`) e `*.parquet` estão no `.gitignore`. O roteiro dos slides não faz parte deste repositório.

## Testes e auditoria

```bash
pip install -r requirements-dev.txt     # inclui o pytest; o resto vem de requirements.txt
python -m pytest -q
python scripts/auditar_pr.py PR-NN      # sete checagens do processo; use --base origin/main
```

Os testes que dependem de `data/processado/` são pulados sem ele. O último registro de suíte completa é o da
reverificação do PR-05: 513 passam, 22 pulados e 3 xfail (os três do PR-01, sobre o formato do `.env`)
(`agentes/registro/PR-05/verificacao.md`). O PR-06 acrescentou 5 testes xfail estritos sobre o formato de `DIA_D`
(`agentes/registro/PR-06/relatorio.md`, item C).

## Limitações conhecidas

Tiradas dos resultados das hipóteses, das decisões, dos relatórios de PR e de `docs/`. Nenhuma foi resolvida só por
estar listada aqui.

**Dados e relógio**
- Os dados terminam em 31/05/2023: não existe verão de 2023, e abril a setembro só existe em 2022, então a cobertura de
  verão da validação é de uma única estação (`agentes/registro/PR-03/relatorio.md`; H20).
- Três leituras do relógio dos dados divergem da letra da tabela do `CLAUDE.md` e seguem **pendentes de decisão do
  portão**; o `CLAUDE.md` não foi alterado: histórico cortado pelo `data_block_id`, que equivale a 09h local no horário
  padrão; `hours_ahead` 22–45 só vale no verão (23–46 no horário padrão: 292 dias); preço e gás "D-1" lidos como
  publicados em D-2, sem conferência com a publicação real do mercado (`docs/tratamento.md`, "Pendências para o portão").
- A causa do fuso do histórico (UTC+3 fixo) é inferida, não confirmada (decisão 1). O efeito no erro do modelo foi medido
  no PR-04: no inverno a correção piora o MAE, no total é inconclusivo, e ela foi mantida por prazo (decisão 16; ver
  [Resultado do modelo](#resultado-do-modelo)).
- O alvo é tratado como kWh, mas a H14 só exclui Wh e MWh; não prova a unidade.
- O preço de desbalanço real não está nos dados: o erro em euros usa o preço do dia (|erro kWh| × €/MWh ÷ 1.000) como
  aproximação (H08; `resultados/FORMATO.md`). Preços só vão até 30/05/2023 23h CET, então as 2.990 linhas de
  31/05/2023 ficam sem erro em euros.
- Só 49 de 112 pontos de clima têm condado; o condado 12 não tem estação e recebe a média nacional, uma leitura da
  decisão 7 que o portão ainda deve confirmar (`docs/tratamento.md`, pendência 4).
- Só duas horas passam de 1.000 €/MWh; a de 07/12/2021 não tem fonte externa verificada, e a fonte do pico de 4.000 €/MWh
  (regulador da Estônia) não foi reaberta pelos agentes (H15, H02).

**Hipóteses**
- Das 27 hipóteses, 19 foram testadas. H07, H09, H17, H19, H21, H23, H25 e H26 ficaram de fora **por prazo, não por
  falta de mérito** (decisões 10 e 13).
- Três resultados são **inconclusivos**: H06 (um mês decide a Parte A), H20 (sem junho a agosto de 2023) e H22 (desenho
  com capacidades desiguais; a decisão 11 foi adiada para o PR-04, que usou modelo único e **não a resolveu**, decisão 17).
- H24 foi confirmada pela letra do critério, mas 13 dos 14 pontos de ganho vêm da escolha da base dos graus-dia, não da
  forma em faixas (sensibilidade feita depois do resultado, fora do critério). A base 10 °C contra 15 °C foi comparada no
  PR-04 e ficou inconclusiva, dentro da amostra (`docs/modelo.md`, seções 5 e 6).
- H04 e a truncagem de neve e precipitação (decisão 15): a H04 foi medida sem a truncagem; o PR-04 **não** rodou o modelo
  de inverno com e sem ela (dispensado por prazo, decisão 17). O ganho de MAE da H04 (5,39% contra o limite de 5%) é frágil.
- Os testes de nível B usam uma só janela de 2023 (fev–mai ou mar–mai), hiperparâmetros fixos e 1 a 3 sementes, com
  ruído entre sementes de 1% a 2% (H03, H10, H22).
- A concentração do custo nas horas caras (H08, 15,7% a 17,2%) vale para a primavera de 2023, de preço calmo (razão 1,95
  contra 3,36 na série inteira); a crise de 2022 não foi medida.

**Código e processo**
- O contrato do job com o modelo é `treinar(dados_dir, ate)` e `prever(dia, modelo)`. No PR-06 ele foi testado só com um
  módulo falso (relatório do PR-06, item G), e a integração com o `src/modelo/` do PR-04 quebrava; o PR-07 corrigiu e
  testa job, tratamento e modelo reais juntos (`tests/test_job_ponta_a_ponta.py`). Há testes de que o alvo posterior ao
  corte não é usado (`docs/modelo.md`, seção 2).
- A `validacao.executar` agora lê a saída de `src/dados/`, e a linha de base gerada assim é idêntica à do PR-03
  (`docs/modelo.md`, seção 1).
- Painel (achados baixos aceitos no PR-06): o MAE do painel mistura as janelas de escolha (J1–J4) e de avaliação (J5–J7)
  do lag; lê 1,36 milhão de linhas em memória; `DIA_D` aceita formatos ambíguos (`05/06/2023` vira 6 de maio, `today`,
  `NaT` com traceback).
- Auditor (`scripts/auditar_pr.py`): a ordem das etapas compara posição numa lista linear de commits, não ancestralidade;
  a isenção de `agentes/**/*.md` é larga; o formato do `.env` é restrito (`agentes/evolucao-processo.md`, Pendências).
- O verificador do PR-06 apagou um volume Docker que julgou ser sobra: o prompt dele ainda não proíbe comandos que
  apagam (proposta pendente em `agentes/evolucao-processo.md`).
- `requirements.txt` não tem lockfile: o `pip-audit` resolve para as versões atuais do índice.
- Análises de negócio (PR-05), achados baixos abertos: números citados à mão fora de `analises/numeros_das_hipoteses.py`,
  jargão sem explicação (desbalanço, mediana, R²), `gerar_analises.py` sem mensagem de domínio quando falta dado
  (`agentes/registro/PR-05/relatorio.md`). A seção g (erro em euros por hora do dia) continua um esqueleto, pendente.
- Uso de IA: quase tudo estimado e sem USD (ver abaixo).

## Como trabalhei com agentes

O projeto foi construído com subagentes do Claude Code (`.claude/agents/`), cada um com um papel, uma lista de fontes e
um modelo. O fluxo completo está em [`agentes/processo.md`](agentes/processo.md); o registro de cada etapa, em
`agentes/registro/`.

### Papéis

| Papel | Modelo (front matter) | Esforço | O que faz |
|---|---|---|---|
| pesquisador | opus | médio | Propõe hipóteses a partir dos dados e de fontes externas; não executa testes. |
| explorador-testador | sonnet | — | Roda exatamente o teste de uma hipótese **aprovada** e registra o resultado contra o critério pré-definido. |
| programador | sonnet | — | Implementa a tarefa de um PR (código, testes, documentação técnica) e abre o PR; não verifica o próprio trabalho. |
| verificador | opus | alto | Recebe só o diff, as hipóteses e o checklist (sem a descrição do programador): procura vazamento, afirmações sem evidência, erro de cálculo e problema de segurança. |
| qa | sonnet | — | Testes funcionais, incluindo casos extremos dos dados. |
| auditor | haiku | — | Roda `scripts/auditar_pr.py`, compila `relatorio.md` e registra o uso de IA; não julga a qualidade do código. |
| redator | sonnet | — | Escreve diário e README a partir do registro (este texto), sobre o `main`. Sem acesso a comando de cálculo. |

Verificar com um modelo diferente do que produziu reduz pontos cegos compartilhados (`agentes/processo.md`). A fase 0
(pré-exploração) foi feita fora do repositório, no Claude.ai, com Opus 5.5 em esforço alto e direção humana contínua; o
pesquisador rodou depois, sem ler a fase 0 (`docs/fase-0/como-foi-executada-fase-0.md`).

### Os dois portões humanos

1. **Portão da hipótese.** Nenhum teste roda sem a hipótese aprovada. Casos reais do registro:
   - A conciliação comparou as 12 hipóteses do pesquisador com as 27 da fase 0 e o humano aprovou uma lista final de 26
     (todas `aprovada`), reescrevendo a H01 como teste de confirmação depois de notar que o critério original havia sido
     escrito sem o dado da fase 0 (correlação máxima sem deslocamento); F21 virou requisito de validação, e F11, F23 e F24
     saíram (`hipoteses/conciliacao.md`).
   - Antes de rodar a H24, a duração do dia foi acrescentada como controle, sem mudar os critérios (decisão 6).
   - O portão do nível C limitou o escopo a H08, H20 e H15 (decisão 13); a H17, liberada pela H04, ficou fora por prazo
     (decisão 10).
   - A H22 inconclusiva teve a decisão adiada para o PR-04, com capacidade igual (decisão 11); a H24, confirmada "pela
     letra", teve a base dos graus-dia mandada para validação fora da amostra (decisão 12).
   - A decisão 15 (truncar `snowfall` e `total_precipitation`) nasceu de um teste vermelho do QA do PR-02 que nenhuma
     hipótese cobria.
2. **Portão do merge.** Nenhum PR é mergeado sem revisão de relatório e do PR. O auditor nunca aprova o merge: o
   relatório diz "APROVADO PELO PROCESSO" e deixa as decisões abertas para o humano. Casos reais:
   - **PR-02:** a primeira verificação **reprovou** o PR (vazamento temporal de 1 h do histórico em dias de horário
     padrão, e a hora repetida do outono descartada sem decisão); o PR voltou ao programador. O auditor reprovou depois
     por ordem das etapas (commit alterado depois da verificação e do QA); a revisão 4 refez a ordem.
   - **PR-03, PR-05:** o auditor reprovou por ordem das etapas; o relatório foi refeito, e no PR-05 a reverificação e o QA
     foram repetidos depois do último código.
   - **PR-01:** 7 rodadas de verificação e 6 revisões; a revisão 6 foi uma exceção decidida no portão (só testes
     reexecutados) e a verificação seguinte achou 3 problemas médios, entre eles um relatório com "APROVADO" enquanto o
     HEAD reprovava.
   - **PR-06:** a verificação achou um problema **alto** (o job treinaria o modelo sem corte em D-2) e outro médio; o
     programador corrigiu cada um com teste de regressão. Fica ao portão o incidente do
     volume apagado.
   - **PR-04:** os resultados da H01 saíram contra a expectativa (a correção de fuso piora o inverno) e o portão decidiu
     mantê-la por prazo (decisão 16); a decisão 15 foi dispensada por prazo e a 11 ficou aberta (decisão 17).
   - Os PRs 01 a 06 estão no `main`.

### Resumo de uso de IA

Fonte: `agentes/registro/uso_ia_execucoes.csv`, uma linha por execução de agente, de todos os papéis e frentes,
**exploração incluída** (as 19 execuções do explorador-testador, o pesquisador e a fase de hipóteses). A tabela abaixo
foi calculada sobre as 91 linhas existentes antes da linha do redator desta entrega (que traz a 92ª).

**Leia com cautela.** Das 91 linhas, **87 são `estimado` e só 4 são `medido`**. Poucas linhas trazem tokens, e os tokens
somados cobrem só essas linhas: o consumo dos subagentes provavelmente não entra no contador da sessão
(`agentes/evolucao-processo.md`, "Medição de uso de IA"). **O USD não foi registrado em nenhuma linha.** Os totais abaixo
não são o consumo total do projeto; nada foi extrapolado.

Por agente:

| Agente | Execuções | Medidas | Estimadas | Modelo | Tokens de entrada registrados | Tokens de saída registrados | USD |
|---|---|---|---|---|---|---|---|
| auditor | 9 | 0 | 9 | claude-haiku-5-5 | 0 | 0 | 0 |
| claude-code (setup, conciliação e portão das hipóteses) | 5 | 3 | 2 | claude-sonnet-5-5 | 181.700 | 0 | 0 |
| explorador-testador | 19 | 0 | 19 | claude-sonnet-5-5 | 0 | 0 | 0 |
| pesquisador | 1 | 1 | 0 | claude-opus-5-5 | 10.200 | 0 | 0 |
| programador | 22 | 0 | 22 | claude-sonnet-5-5 | 0 | 0 | 0 |
| qa | 11 | 0 | 11 | claude-sonnet-5-5 | 0 | 0 | 0 |
| sessão principal | 2 | 0 | 2 | claude-sonnet-5-5 | 0 | 0 | 0 |
| verificador | 22 | 0 | 22 | claude-opus-5-5 | 565.000 | 73.000 | 0 |

Por frente:

| Frente | Execuções | Medidas | Estimadas | Modelos | Tokens de entrada registrados | Tokens de saída registrados | USD |
|---|---|---|---|---|---|---|---|
| PR-01 | 19 | 0 | 19 | haiku, opus, sonnet | 475.000 | 61.000 | 0 |
| PR-02 | 17 | 0 | 17 | haiku, opus, sonnet | 90.000 | 12.000 | 0 |
| PR-03 | 13 | 0 | 13 | haiku, opus, sonnet | 0 | 0 | 0 |
| PR-05 | 9 | 0 | 9 | haiku, opus, sonnet | 0 | 0 | 0 |
| PR-06 | 7 | 0 | 7 | haiku, opus, sonnet | 0 | 0 | 0 |
| hipóteses (H01–H27: pesquisador, exploração e testes) | 21 | 1 | 20 | opus, sonnet | 10.200 | 0 | 0 |
| conciliação | 1 | 1 | 0 | sonnet | 24.400 | 0 | 0 |
| decisão do portão das hipóteses | 1 | 1 | 0 | sonnet | 49.500 | 0 | 0 |
| decisão do portão do nível A | 1 | 0 | 1 | sonnet | 0 | 0 | 0 |
| setup (download dos dados) | 1 | 1 | 0 | sonnet | 107.800 | 0 | 0 |
| tratamento de preços em hora local | 1 | 0 | 1 | sonnet | 0 | 0 | 0 |

Observações: (i) nas linhas `medido` o valor é o total informado, sem separar entrada e saída (registrado em
`tokens_entrada`); (ii) os 475.000 e 565.000 tokens do verificador são estimativas "grosseiras pelo tamanho do
contexto", segundo as próprias notas do CSV; (iii) a frente `PR-04` não aparece porque esta tabela não foi recalculada depois do PR-04 entrar no `main`; soma
pendente sobre o CSV atual;
(iv) a tabela consolidada por PR (`uso_ia.csv`) deixa `pct_*` e `usd_*` vazios pelo mesmo motivo.

### Evolução do processo

[`agentes/evolucao-processo.md`](agentes/evolucao-processo.md) registra o que o processo revelou sobre si mesmo:

- **Rodadas de verificação demais (PR-01: 7 verificações e 6 revisões ao fim).** Cada rodada trazia achados novos ou
  repetidos e cada vez menos graves, as correções criavam achados novos, e o QA ficava desatualizado por código alterado
  depois dele. Sete melhorias propostas; a primeira (só achado crítico ou alto devolve o PR; médio e baixo viram lista de
  pendências) foi **aplicada a partir do PR-02, por decisão no portão**. As demais: primeira verificação exaustiva com
  seção de cobertura, correção em lote com teste de regressão por achado, reverificação restrita ao diff, achado repetido
  não abre rodada, código congelado antes do QA e limite de 2 rodadas.
- **Pesquisador com pouca cobertura de consumo**, o alvo obrigatório: rodou sem diálogo e sem a fase 0 (causas candidatas
  em `hipoteses/conciliacao.md`, Observações). Não corrigido por prazo.
- **Medição de uso de IA:** a fonte dos tokens dos subagentes continua indefinida.
- **Incidente do PR-06:** o verificador apagou um volume Docker; a proposta é proibir comandos que apagam no prompt dele e
  restringir o Bash.
- Pendências do auditor e do `.env` listadas no arquivo.

## Resultado do modelo

Fonte de tudo abaixo: `docs/modelo.md`, `resultados/modelo_metricas.json` e `hipoteses/decisoes.md` (decisões 16 e 17).
Um LightGBM único prevê consumo e produção de cada segmento; a linha de base é o lag de 168 h do PR-03.

**Erro em euros primeiro.** Nas mesmas 1.362.340 linhas, o erro em euros cai de 15,20 milhões (15.202.621 €) para 10,92
milhões (10.920.833 €), **−28,2%**. O MAE cai de 69,97 para 49,28 kWh, **−29,6%**. Ressalva: o euro usa o preço do mercado
do dia seguinte, não o preço de desbalanço (que não está nos dados); serve para comparar modelo e linha de base, não como
valor absoluto da conta.

O modelo vence em todas as 7 janelas, nas quatro estações e nas duas séries (produção 62,50 → 37,90 kWh; consumo
77,44 → 60,67).

| Janela | MAE base (kWh) | MAE modelo (kWh) |
|---|---:|---:|
| J1 | 75,46 | 58,54 |
| J2 | 80,65 | 55,09 |
| J3 | 65,77 | 44,03 |
| J4 | 48,96 | 36,21 |
| J5 | 45,66 | 33,49 |
| J6 | 69,13 | 46,96 |
| J7 | 105,71 | 71,51 |

**Fora da escolha do lag.** Os 69,97 da linha de base incluem J1–J4, que serviram para escolher o lag; só em J5–J7 a
base é 73,22 kWh (`baseline_metricas.json`, `mae_kwh_avaliacao`). O `modelo_metricas.json` traz o MAE do modelo por janela,
mas **não separa um MAE agregado do modelo só em J5–J7**; por isso o texto não o cita. Janela a janela, em J5, J6 e J7 o
modelo também vence (tabela acima). O modelo também não escolheu hiperparâmetros na avaliação: perda e número de árvores
foram escolhidos antes da J1, em fev–mar/2022.

**De onde vem o ganho.** 95,8% do ganho do modelo vêm dos lags e médias do alvo (`media_7d_mesma_hora` 62%, `lag_168h`
20%). Clima previsto e graus-dia somam 1,5%, o clima medido 0,2%, o feriado 0,12% e a neve 0,1%. Isso vale para o MAE geral;
não diz que clima, feriado e neve sejam irrelevantes em dias específicos, o que o PR não mediu.

**H01 (correção de fuso do histórico), conclusão corrigida (decisão 16).** No inverno, a única estação em que a correção
muda as horas, ela **piora** o MAE em 0,275 kWh (33,372 com correção contra 33,097 sem; intervalo de 95% de +0,09 a +0,45,
que não inclui zero). No total, o resultado é **inconclusivo**: +0,11 kWh (IC de −0,03 a +0,25) e 0,03% em euros. O portão
decidiu **manter a correção por prazo**. Ressalvas: uma só semente por variante; os atributos `hist_*` respondem por só
0,2% do ganho; por que a correção não ajuda é uma explicação não testada. A revisão (várias sementes, hora de cada `hist_*`)
está nas pendências de `agentes/evolucao-processo.md`.

**Limitações do relatório do PR-04** (`docs/modelo.md`, seção 6):
- Decisão 15 (truncagem de neve e precipitação previstas) dispensada por prazo: o efeito não foi medido, só inferido como
  desprezível (neve = 0,1% do ganho).
- Decisão 11 (modelo único contra separados, H22) continua aberta; o PR-04 usa modelo único.
- Base de graus-dia 10 °C contra 15 °C: inconclusiva (MAE 49,60 contra 49,18, diferença menor que o ruído de semente de
  0,72 kWh) e feita dentro da amostra (fev–mai/2023 está em J6–J7).
- Uma só semente por variante; hiperparâmetros não ajustados além da perda e do número de árvores.
- Segmentos novos: um segmento que só aparece no alvo de D e não está na foto de D-2 fica sem previsão (180 segmentos-dia
  em 49 dias do período).
- Achados baixos da verificação sem correção: hora repetida do outono descartada nas duas ocorrências (comentário e filtro
  divergem); o teste com dados reais só envenena o alvo (o envenenamento de todas as bases está só no teste sintético); os
  testes de aceite leem o JSON, então uma regressão só aparece quando ele é regerado; `prever` usa estado global
  (`_ULTIMO`) e não valida o tipo de `D`, a resolver no PR-06.

**Mantido pendente:** a seção g de `analises/negocio.md` (erro em euros por hora do dia) e a comparação do modelo com a
linha de base no painel não constam do `docs/modelo.md`.
