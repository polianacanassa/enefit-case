"""Tabela de calendário com feriados da Estônia.

Decisão 9 (H11 confirmada): atributo de feriado entra no modelo, pela biblioteca `holidays` (país EE). A versão
da biblioteca fica registrada na tabela (`versao_holidays`), porque o calendário muda entre versões.
O calendário é conhecido com antecedência, então não cria vazamento; a véspera de D usa o feriado de D+1,
que já é conhecido em D-1.
"""
from __future__ import annotations

import holidays
import pandas as pd


def tabela_calendario(inicio: str | pd.Timestamp, fim: str | pd.Timestamp) -> pd.DataFrame:
    """Uma linha por dia de `inicio` a `fim` (inclusive).

    Colunas: data, dia_semana (0 = segunda), fim_de_semana, feriado, nome_feriado,
    vespera_feriado (o dia seguinte é feriado), versao_holidays.
    """
    inicio, fim = pd.Timestamp(inicio).normalize(), pd.Timestamp(fim).normalize()
    anos = range(inicio.year, fim.year + 2)  # +1 ano: a véspera de 31/12 olha para 01/01
    fer = holidays.country_holidays("EE", years=list(anos))
    dias = pd.date_range(inicio, fim, freq="D")
    tab = pd.DataFrame({"data": dias})
    tab["dia_semana"] = tab["data"].dt.day_of_week.astype("int8")
    tab["fim_de_semana"] = tab["dia_semana"] >= 5
    tab["feriado"] = tab["data"].dt.date.map(lambda d: d in fer)
    tab["nome_feriado"] = tab["data"].dt.date.map(lambda d: fer.get(d))
    tab["vespera_feriado"] = (tab["data"] + pd.Timedelta(days=1)).dt.date.map(lambda d: d in fer)
    tab["versao_holidays"] = holidays.__version__
    return tab
