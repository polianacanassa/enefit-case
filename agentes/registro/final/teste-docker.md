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
- O erro em euros e as linhas batem com `resultados/baseline_metricas.json` e com `resultados/FORMATO.md` (1.362.340 linhas
  com previsão do lag de 168 h; 15.202.621 € somados). O MAE do painel (69,97 kWh) é calculado sobre essas 1.362.340 linhas;
  o 69,99 kWh do JSON e do `DIARIO.md` é sobre as 1.361.832 linhas comuns aos lags de 168 h e 48 h. Não recalculei o 69,97
  aqui: ele vem do painel, como informado.

## Limites
- O teste cobre o caminho Docker no Codespaces. O caminho sem Docker (`pip install` e `scripts/job.py`) não fez parte dele.
- Sem log, captura de tela ou commit da execução anexados.
- O modelo (PR-04) ainda não existe no `main`: o painel mostrou só a linha de base.
