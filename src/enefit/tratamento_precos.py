"""Alinhamento de hora dos preços de eletricidade à hora local da Estônia.

Decisão: o `forecast_date` de `electricity_prices.csv` está em hora da Europa Central (CET/CEST),
1 h atrás de Europe/Tallinn (EET/EEST) o ano todo, porque as duas zonas trocam de horário no mesmo
instante UTC. Evidência: hipótese H27 (`hipoteses/resultados/H27-alinhamento-hora-precos.md`) e decisão 3
de `hipoteses/decisoes.md`. Na primavera o arquivo perde a hora das 02h (CET); o alvo e a previsão,
a das 03h (EET).

Relógio dos dados: o alinhamento só muda o rótulo de hora. A disponibilidade de uma linha continua sendo
a da linha original (`origin_date`, `data_block_id`). A linha de 23:00 CET do dia D vira 00:00 local do
dia D+1, mas foi publicada junto com o dia D. Para prever o dia X use sempre as linhas com
`data_block_id` do dia X-1 ou anterior, nunca o dia local, e não selecione por `datetime_local`.
"""
from __future__ import annotations

import argparse
import sys

import pandas as pd

DESLOCAMENTO = pd.Timedelta(hours=1)
FUSO_LOCAL = "Europe/Tallinn"
COLUNAS_OBRIGATORIAS = ("forecast_date", "euros_per_mwh", "origin_date", "data_block_id")


def _ultimo_domingo_de_marco(ano: int) -> pd.Timestamp:
    ultimo = pd.Timestamp(year=ano, month=3, day=31)
    return (ultimo - pd.Timedelta(days=(ultimo.day_of_week + 1) % 7)).normalize()


def verificar_premissa(precos: pd.DataFrame) -> list[pd.Timestamp]:
    """Confirma que o arquivo ainda tem a estrutura que sustenta o deslocamento de +1 h.

    O `forecast_date` não pode ter duplicatas, e as únicas horas ausentes da grade horária devem ser as
    das 02h no último domingo de março (hora inexistente no relógio CET/CEST). Qualquer outra lacuna, ou
    uma lacuna às 03h, indica que o arquivo não está no relógio assumido e levanta ValueError.
    Devolve a lista das horas ausentes esperadas.
    """
    faltam = [c for c in COLUNAS_OBRIGATORIAS if c not in precos.columns]
    if faltam:
        raise ValueError(f"colunas ausentes: {faltam}")
    if precos["forecast_date"].duplicated().any():
        raise ValueError("forecast_date duplicado: a premissa de hora única por linha não vale")
    grade = pd.date_range(precos["forecast_date"].min(), precos["forecast_date"].max(), freq="h")
    ausentes = list(grade.difference(pd.DatetimeIndex(precos["forecast_date"])))
    inesperadas = [h for h in ausentes if not (h.hour == 2 and h.normalize() == _ultimo_domingo_de_marco(h.year))]
    if inesperadas:
        raise ValueError(
            "horas ausentes fora do padrão CET/CEST (esperado: só 02h no último domingo de março): "
            f"{[str(h) for h in inesperadas]}"
        )
    return ausentes


def alinhar_precos_hora_local(precos: pd.DataFrame, validar: bool = True) -> pd.DataFrame:
    """Devolve uma cópia dos preços com a hora local da Estônia.

    Colunas acrescentadas (as originais não são alteradas):
      datetime_local  forecast_date + 1 h (hora de Europe/Tallinn, sem fuso no valor)
      origin_local    origin_date + 1 h
      hora_troca      True quando a hora local é ambígua (repetida na troca de outono); a linha
                      representa a própria troca e deve ser tratada como tal
    Na primavera a hora local 03:00 não existe e fica sem linha, igual ao alvo, que tem `target` nulo nela.
    """
    if validar:
        verificar_premissa(precos)
    saida = precos.copy()
    saida["datetime_local"] = saida["forecast_date"] + DESLOCAMENTO
    saida["origin_local"] = saida["origin_date"] + DESLOCAMENTO
    com_fuso = saida["datetime_local"].dt.tz_localize(FUSO_LOCAL, ambiguous="NaT", nonexistent="NaT")
    saida["hora_troca"] = com_fuso.isna()
    return saida


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Alinha electricity_prices.csv à hora local da Estônia (+1 h).")
    ap.add_argument("--entrada", required=True, help="caminho de electricity_prices.csv")
    ap.add_argument("--saida", required=True, help="CSV de saída (gravar em data/, que está no .gitignore)")
    args = ap.parse_args(argv)
    precos = pd.read_csv(args.entrada, parse_dates=["forecast_date", "origin_date"])
    ausentes = verificar_premissa(precos)
    saida = alinhar_precos_hora_local(precos, validar=False)
    saida.to_csv(args.saida, index=False)
    print(f"linhas: {len(saida)} (todas deslocadas em +1 h)")
    print(f"horas ausentes esperadas (primavera, 02h CET): {[str(h) for h in ausentes]}")
    print(f"linhas com hora_troca (outono): {int(saida.hora_troca.sum())} -> {[str(h) for h in saida[saida.hora_troca].datetime_local]}")
    print(f"gravado em {args.saida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
