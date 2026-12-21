# PR-04 — Modelo de consumo e produção contra a linha de base

## Objetivo
Modelo de consumo e produção contra a linha de base do PR-03, com erro em euros.

## Escopo (`src/modelo/`, `tests/`, `docs/modelo.md`)
1. LightGBM único com `is_consumption` como atributo, usando `src/dados/` e a validação de `src/validacao/`
   (trocar a leitura mínima do PR-03 pela de `src/dados/`).
   Atributos conforme `hipoteses/decisoes.md`: lags do alvo de no mínimo 48 h; capacidade e número de pontos
   (modelagem em nível, H10); clima previsto de D; radiação também no modelo de consumo (H16); graus-dia com base 15 °C;
   feriado (H11); neve (H04).
2. Erro em euros obrigatório: |erro_kwh| × preço do day-ahead da hora (€/MWh) ÷ 1000 (H14). O preço é usado só na
   avaliação, nunca como atributo. Documentar que o preço do day-ahead é uma aproximação, porque o preço de desbalanço
   não está nos dados.
3. Comparação obrigatória: com e sem a correção de fuso do histórico (H01), em MAE e em euros.
   Só se sobrar tempo: graus-dia com base 10 °C contra 15 °C.
4. Interface: `treinar()` e `prever(D)`, com `prever(D)` devolvendo o formato de `resultados/previsoes_baseline.parquet`.
   Gravar `resultados/previsoes_modelo.parquet`.
5. `docs/modelo.md`: MAE e erro em euros do modelo contra a linha de base, geral, por `is_consumption` e por estação,
   e o resultado da comparação da H01.

## Critérios de aceite
- Nenhum atributo viola o relógio dos dados (teste).
- O modelo supera a linha de base em MAE.
- Erro em euros calculado e documentado.
- Números reproduzíveis com semente fixa.

## Fora do escopo
Modelos separados (H22), pesos por preço (H23), painel.

## Notas de execução
- Branch de trabalho da sessão: `claude/compassionate-dirac-8j0pcq`, reiniciada a partir da `main` depois do merge do PR #7 (PR-02).
