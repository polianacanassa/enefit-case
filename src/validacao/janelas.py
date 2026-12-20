"""Janelas crescentes e o relógio dos dados.

Para prever o dia D só existe o alvo até D-2 (CLAUDE.md). `ATRASO_ALVO_DIAS` é essa regra.
Cada janela avalia os dias de `inicio` a `fim` (inclusive). O alvo disponível para o dia D é sempre o
de datas <= D-2, que cresce a cada dia e a cada janela (janelas crescentes: o histórico nunca encolhe).
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

ATRASO_ALVO_DIAS = 2
LAG_MINIMO_HORAS = 24 * ATRASO_ALVO_DIAS


@dataclass(frozen=True)
class Janela:
    nome: str
    inicio: pd.Timestamp  # primeiro dia D avaliado
    fim: pd.Timestamp  # último dia D avaliado (inclusive)

    def dias(self) -> pd.DatetimeIndex:
        return pd.date_range(self.inicio, self.fim, freq="D")

    def fim_treino(self) -> pd.Timestamp:
        """Último dia de alvo que um modelo pode usar para treinar para esta janela inteira.

        É o D-2 do primeiro dia avaliado; durante a janela o histórico ainda cresce (D-2 de cada dia).
        """
        return ultimo_alvo_disponivel(self.inicio)


def ultimo_alvo_disponivel(dia: pd.Timestamp) -> pd.Timestamp:
    """Última data de alvo disponível às 11h de D-1 para prever o dia `dia`: D-2."""
    return pd.Timestamp(dia).normalize() - pd.Timedelta(days=ATRASO_ALVO_DIAS)


def janelas_crescentes(cortes: list[str], fim_dados: str) -> list[Janela]:
    """Uma janela por corte: vai do corte até o dia anterior ao próximo corte (a última, até `fim_dados`)."""
    cs = [pd.Timestamp(c) for c in cortes]
    if cs != sorted(set(cs)):
        raise ValueError("cortes devem ser crescentes e sem repetição")
    if pd.Timestamp(fim_dados) < cs[-1]:
        raise ValueError(f"fim_dados ({fim_dados}) anterior ao último corte ({cs[-1].date()}): janela vazia")
    fins = [c - pd.Timedelta(days=1) for c in cs[1:]] + [pd.Timestamp(fim_dados)]
    return [Janela(f"J{i + 1}", c, f) for i, (c, f) in enumerate(zip(cs, fins))]


# Cortes bimestrais de abr/2022 a abr/2023. Os dados vão de 2021-09-01 a 2023-05-31, então abr–set só
# existe em 2022 (e abr–mai em 2023): as janelas cobrem primavera e verão (F21).
CORTES_PADRAO = ["2022-04-01", "2022-06-01", "2022-08-01", "2022-10-01", "2022-12-01", "2023-02-01", "2023-04-01"]
FIM_DADOS = "2023-05-31"


def janelas_padrao() -> list[Janela]:
    return janelas_crescentes(CORTES_PADRAO, FIM_DADOS)


def meses_cobertos(janelas: list[Janela]) -> set[int]:
    return {d.month for j in janelas for d in j.dias()}
