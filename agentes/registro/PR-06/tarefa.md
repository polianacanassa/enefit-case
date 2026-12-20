# PR-06 — Docker: job do dia D e painel

## Objetivo
`docker compose up` roda o pipeline do dia D e sobe o painel.

## Escopo
`app/`, `Dockerfile`, `docker-compose.yml`, `scripts/`, `tests/`, README seção "Como rodar".

1. Serviço `job`: `baixar_dados.sh` (se `data/` estiver vazio) → tratamento de `src/dados/` → `treinar()` e
   `prever(D)` de `src/modelo/`. Enquanto `src/modelo/` não existir, usa a linha de base de `src/validacao/`.
   Grava em `resultados/`.
2. Serviço `painel` (Streamlit): lê `resultados/previsoes_*.parquet`; filtros por condado, segmento,
   consumo/produção e período; gráfico previsto contra real; MAE e erro em euros; comparação modelo contra
   linha de base quando os dois existirem.
3. Sem segredo na imagem; o token do Kaggle entra por variável de ambiente (`.env.example`). Container sem root.
4. README: rodar do zero com `docker compose up`, incluindo o token do Kaggle.

## Critérios de aceite
- `docker compose up` do zero sobe job e painel.
- O painel abre com a linha de base real.
- Nenhum segredo no repositório nem na imagem.

## Fora do escopo
Nuvem, Neon, API.

## Hipóteses relacionadas
Nenhuma citada na tarefa. Contexto: decisão 14 de `hipoteses/decisoes.md` (custo em euros com e sem a hora de
4.000 €/MWh) e formato de `resultados/FORMATO.md`.
