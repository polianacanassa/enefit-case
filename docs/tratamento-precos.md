# Tratamento do alinhamento de hora dos preços

Código: `src/enefit/tratamento_precos.py`. Testes: `tests/test_tratamento_precos.py`.

**Regra.** O `forecast_date` de `electricity_prices.csv` está em hora da Europa Central (CET/CEST). A hora local da Estônia (usada pelo alvo e pela previsão) é esse valor **mais 1 h**, o ano todo. Evidência: hipótese H27 e decisão 3 em `hipoteses/decisoes.md`.

**O que a função faz.** `alinhar_precos_hora_local` devolve uma cópia com três colunas novas e não altera as originais:

| Coluna | Significado |
|---|---|
| `datetime_local` | `forecast_date` + 1 h |
| `origin_local` | `origin_date` + 1 h |
| `hora_troca` | verdadeiro na hora repetida do outono; tratar como a própria troca |

Na primavera a hora local 03:00 não existe e fica sem linha, como no alvo (`target` nulo). O arquivo tem 2 horas ausentes (02h CET de 27/03/2022 e 26/03/2023) e 2 linhas com `hora_troca` (30/10/2022 e 31/10/2021, 03:00 local).

**Guarda.** `verificar_premissa` falha se houver duplicata de `forecast_date` ou uma hora ausente que não seja 02h no último domingo de março. Isso impede aplicar +1 h a um arquivo que já esteja em hora local.

**Relógio dos dados.** O alinhamento só muda o rótulo. A disponibilidade continua a da linha original: para prever o dia X, use as linhas com `data_block_id` do dia X-1 ou anterior. Não selecione por `datetime_local`, porque a linha de 23:00 CET do dia D vira 00:00 local do dia D+1 e foi publicada com o dia D.

**Uso.**

```bash
pip install -r requirements.txt
python -m pytest
PYTHONPATH=src python -m enefit.tratamento_precos \
  --entrada data/extraido/electricity_prices.csv \
  --saida data/processado/electricity_prices_local.csv
```

`data/` está no `.gitignore`: a saída não entra no Git.
