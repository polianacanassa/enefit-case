# Teste do `docker compose up --build` do zero, no GitHub Codespaces

Data: 20/12/2026
Quem testou: a responsável pelo projeto, **fora da sessão de agentes**. Este registro foi escrito a partir do que ela
informou; os agentes não executaram nem presenciaram o teste, e não há log anexado.

## O que foi feito
- `docker compose up --build`, do zero, num GitHub Codespaces.
- Credencial: o secret `KAGGLE_API_TOKEN` do Codespaces, que chega como variável de ambiente do terminal (sem `.env`).

## O que aconteceu
- O serviço `job` terminou: baixou os dados, tratou e rodou a linha de base.
- O painel abriu na porta 8501 com a linha de base.
- Números mostrados pelo painel (linha de base do lag de 168 h):
  - MAE de **69,97 kWh**;
  - erro em euros de **15.202.621 €**;
  - **1.362.340** linhas.

## Como isto se liga ao resto do registro
- Fecha a pendência "Docker do zero não verificado" do PR-06 (`agentes/registro/PR-06/relatorio.md`, itens D e E), em que o
  ambiente dos agentes não tinha daemon do Docker e bloqueava `deb.debian.org`.
- Os três números batem com `resultados/baseline_metricas.json`: o MAE de 69,97 kWh é `metricas.lag168h.geral[0].mae_kwh`
  (69,969), o erro em euros de 15.202.621 € é `metricas.lag168h.geral[0].erro_eur_total` e as 1.362.340 linhas são
  `metricas.lag168h.geral[0].n` (igual a `cobertura.lag168h.n_previstas`). O 69,99 kWh que o `DIARIO.md` trazia antes é
  `mae_kwh_nas_linhas_comuns.lag168h`, sobre as 1.361.832 linhas comuns aos lags de 168 h e 48 h, e não é o MAE da linha de
  base. Conferido no JSON versionado; a execução em si, no Codespaces, vem do relato da responsável.

## Limites
- O teste cobre o caminho Docker no Codespaces. O caminho sem Docker (`pip install` e `scripts/job.py`) não fez parte dele.
- Sem log, captura de tela ou commit da execução anexados.
- O modelo (PR-04) ainda não existe no `main`: o painel mostrou só a linha de base.
