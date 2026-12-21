# Case Enefit — previsão de consumo e geração de prosumidores

Case técnico para a vaga de Cientista de Dados Sênior na Soul Technology, a partir da competição
"Enefit – Predict Energy Behavior of Prosumers" (Kaggle).

Status: em construção.

## Dados
Os dados não estão neste repositório: as regras da competição proíbem redistribuí-los.
Baixe pela página da competição no Kaggle e coloque os arquivos em `data/`,
ou rode `scripts/baixar_dados.sh` (baixa para `data/raw/` e descompacta em `data/extraido/`).
Fora da nuvem, defina `KAGGLE_API_TOKEN` (ver `.env.example`).

## Como rodar
Requer Docker com Compose. Do zero:

```bash
git clone https://github.com/polianacanassa/enefit-case.git
cd enefit-case
cp .env.example .env        # o .env fica fora do Git
# edite o .env e preencha KAGGLE_API_TOKEN (Kaggle > Settings > API)
docker compose up --build
```

- O serviço `job` baixa os dados do Kaggle (só se ainda não estiverem no volume `dados`), roda a linha de base
  de `src/validacao/` e grava `resultados/previsoes_baseline.parquet` (cerca de 1 min depois do download, que tem
  cerca de 244 MB). Quando `src/modelo/` existir, o job também treina e prevê, e grava `previsoes_modelo.parquet`
  (contrato em `scripts/job.py`). Antes da linha de base, o job roda o tratamento (`python -m dados.pipeline`, de `data/extraido` para `data/processado`).
- O serviço `painel` sobe junto, em <http://localhost:8501>. Até o job terminar, ele mostra um aviso; depois, basta
  recarregar a página. Filtros por condado, segmento, consumo/produção e período; previsto contra real; MAE e
  erro em euros (com e sem a hora de 4.000 €/MWh, decisão 14 de `hipoteses/decisoes.md`); comparação entre
  modelo e linha de base quando os dois existirem.
- O token do Kaggle entra só por variável de ambiente (no `.env`, lido pelo Compose, ou no ambiente do seu shell).
  Ele não vai para a imagem, e o `.dockerignore` deixa de fora `.env`, `data/` e `resultados/`.
- Os containers rodam sem root (usuário `app`). Os dados e os resultados ficam em volumes nomeados (`dados` e
  `resultados`), então nada é criado como root na sua pasta. `docker compose down -v` apaga os volumes.
- Para refazer só o job: `docker compose run --rm job`. Para o modelo (quando `src/modelo/` existir): `DIA_D=2023-05-31 docker compose run --rm job`. Sem `DIA_D` o modelo não roda; o job treina só com alvo até D-2.
- O painel só é publicado em `127.0.0.1`. Para expor na rede, troque a porta no `docker-compose.yml`.

Sem Docker: `pip install -r requirements.txt`, depois `PYTHONPATH=src python scripts/job.py` e
`PYTHONPATH=src streamlit run app/painel.py`.

## Testes e auditoria
```bash
pip install -r requirements-dev.txt
python -m pytest -q
python scripts/auditar_pr.py PR-NN
```

## Como o trabalho é feito
O projeto é desenvolvido com subagentes do Claude Code (`.claude/agents/`), com dois portões
humanos: aprovação de hipóteses e merge. O processo está em `agentes/processo.md`, e o
registro de cada etapa em `agentes/registro/`.
