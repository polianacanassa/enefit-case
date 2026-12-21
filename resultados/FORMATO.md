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
| `real_kwh` | float, nulo só em previsão de dia sem alvo | alvo observado (kWh) |
| `erro_kwh` | float, nulo junto com `real_kwh` | `previsto_kwh − real_kwh` (com sinal) |
| `preco_eur_mwh` | float, pode ser nulo | preço do mercado do dia no horário de D, **só para avaliação** |
| `erro_eur` | float, pode ser nulo | `|erro_kwh| × preco_eur_mwh ÷ 1000`; nulo quando não há preço |

Observações:
- **Linhas sem previsão ficam de fora** (não há linha com `previsto_kwh` nulo). Das 1.367.540 linhas de alvo
  dentro das janelas, 1.362.340 têm previsão com lag de 168 h (5.200 ficam de fora) e 1.365.544 com lag de
  48 h. Ficam de fora as linhas sem a hora-fonte: a primeira semana de unidades novas, as 03h logo depois
  das trocas de horário (a hora-fonte foi descartada, H02) e unidades com lacuna no alvo (blocos de 7 dias
  com lag de 168 h). Quem comparar um modelo com esta linha de base deve comparar nas linhas em comum.
  `baseline_metricas.json` traz `n_alvo_nas_janelas` e `cobertura` das duas.
- **Preço:** vem de `electricity_prices.csv` com o alinhamento de hora da H27 (+1 h). O arquivo termina em
  2023-05-30 23:00 (CET), que vira 2023-05-31 00:00 local, e o alvo vai até 2023-05-31 23:00. As horas 1 a 23
  de 2023-05-31 ficam sem preço: `preco_eur_mwh` e `erro_eur` nulos (2.990 linhas). O erro em euros da
  última janela cobre um dia a menos que o MAE em kWh; `n_sem_preco` nas métricas registra isso.
- **Preço negativo:** há 29 horas com preço negativo (mínimo de −10,06 €/MWh). Nelas `erro_eur` sai
  negativo, e `erro_eur_total` e `erro_eur_medio` são custo líquido, não soma de valores absolutos.
  Essas horas respondem por 0,009% do custo líquido; somar os valores em módulo daria um total 0,018%
  maior que o líquido (efeito desprezível).
- **Hora de pico (H15):** a hora de 4.000 €/MWh (2022-08-17, 18h local) fica nos dados.
  As métricas trazem `erro_eur_total` e `erro_eur_total_sem_pico` (preço < 4.000 €/MWh).
- **Ordem:** as linhas vêm ordenadas pela chave, e `validar_formato` confere isso.
- O arquivo traz só a linha de base escolhida (a de menor MAE nas linhas que as duas cobrem, nas janelas de escolha).
  `resultados/baseline_metricas.json` registra as duas, com `janelas_vencidas` (em quantas das 7 janelas
  cada lag tem o menor MAE). O lag é escolhido nas primeiras 4 das 7 janelas
  (J1–J4, abr–nov/2022) e avaliado fora da escolha nas 3 últimas (J5–J7, dez/2022–mai/2023):
  `mae_kwh_escolha` e `mae_kwh_avaliacao` no JSON. Com mais candidatos, o PR-04 deve manter essa separação.
- `baseline_metricas.json` tem agregados (sem dados brutos) e é versionado.


## `previsoes_modelo.parquet` (PR-04)

Mesmo formato, mesmas colunas e mesma chave. Traz as previsões do LightGBM (`docs/modelo.md`) para todas as linhas do alvo dentro das 7 janelas (1.367.540 linhas, 5.200 a mais que a linha de base). Gere com `PYTHONPATH=src python -m modelo.avaliar`; o arquivo fica fora do Git. `modelo_metricas.json`, `modelo_escolha.json` e `modelo_importancia.json` são agregados e versionados.

`validar_formato` aceita `real_kwh` e `erro_kwh` nulos, e só juntos, para o dia que `modelo.prever(D)` devolve em produção, antes de existir o alvo de D (`erro_eur` fica nulo também). `previsto_kwh` nunca é nulo. Os arquivos de avaliação (`previsoes_baseline.parquet`, `previsoes_modelo.parquet`) não têm nulo nesses campos.
