# Formato de `resultados/previsoes_baseline.parquet`

O arquivo fica fora do Git (`*.parquet` no `.gitignore`). Gere com:

```bash
PYTHONPATH=src python -m validacao.executar --dados data/extraido --saida resultados
```

Uma linha por (`data`, `hora`, `condado`, `is_business`, `product_type`, `is_consumption`), chave única.
Linhas ordenadas por essa chave. A definição executável é `src/validacao/formato.py` (`validar_formato`).

| Coluna | Tipo | Significado |
|---|---|---|
| `data` | datetime64, meia-noite | dia D previsto (hora local da Estônia) |
| `hora` | int (0–23) | hora local de D |
| `condado` | int | `county` do `train.csv` |
| `is_business` | int (0/1) | |
| `product_type` | int | |
| `is_consumption` | int (0/1) | 1 = consumo, 0 = produção |
| `previsto_kwh` | float | previsão da linha de base (kWh, H14) |
| `real_kwh` | float | alvo observado (kWh) |
| `erro_kwh` | float | `previsto_kwh − real_kwh` (com sinal) |
| `preco_eur_mwh` | float, pode ser nulo | preço do mercado do dia no horário de D, **só para avaliação** |
| `erro_eur` | float, pode ser nulo | `|erro_kwh| × preco_eur_mwh ÷ 1000`; nulo quando não há preço |

Observações:
- Só entram linhas com fonte para a previsão: os primeiros dias da série (sem lag) ficam de fora.
- O preço vem de `electricity_prices.csv` com o alinhamento de hora da H27 (+1 h). O arquivo de preços termina
  uma hora antes do alvo, então a última hora de 2023-05-31 fica sem preço (nulo).
- O arquivo traz só a linha de base escolhida (a de menor MAE nas linhas que as duas cobrem).
  `resultados/baseline_metricas.json` registra as duas.
- `baseline_metricas.json` tem agregados (sem dados brutos) e é versionado.
