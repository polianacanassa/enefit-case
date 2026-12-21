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
4. Interface: `treinar()` e `prever(D)` (contrato alterado, ver "Mudança de contrato"), com `prever(D)` devolvendo o formato de `resultados/previsoes_baseline.parquet`.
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

## Mudança de contrato (verificação do PR-06)
A interface passa a ser `treinar(dados_dir, ate)`, com `ate` = D-2 (o modelo nunca treina com alvo posterior a D-2), e
`prever(D)`. `ate` é obrigatório (não existe "treinar com tudo"), e o teste do corte está em
`tests/modelo/test_modelo.py::test_o_treino_nunca_usa_alvo_posterior_ao_corte`. Item 4 do escopo acima fica lido assim.

## Ajustes depois da verificação (portão)
- Conclusão da H01 reescrita pelos números do inverno; correção de fuso mantida por prazo (decisão 16).
- `prever(D)`: grade a partir da foto de clientes de D-2; dia sem alvo devolve `real_kwh` e `erro_kwh` nulos, e
  `validar_formato` aceita nulos só nesses dois campos.
- Decisão 15 (truncagem de neve) dispensada por prazo; decisão 11 continua aberta. `lightgbm==4.7.0`.
