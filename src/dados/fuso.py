"""Conversão do rótulo de hora do histórico (UTC+3 fixo) para a hora local da Estônia (decisão 1, H01)."""
from __future__ import annotations

import pandas as pd

FUSO_ROTULO_HISTORICO = "Etc/GMT-3"  # UTC+3 fixo (a sigla do tz database tem o sinal invertido)
FUSO_LOCAL = "Europe/Tallinn"


def rotulo_para_local(rotulo: pd.Series | pd.DatetimeIndex | pd.Timestamp):
    """Rótulo (UTC+3 fixo, sem fuso no valor) → hora local de Europe/Tallinn, sem fuso no valor."""
    if isinstance(rotulo, pd.Timestamp):
        return rotulo.tz_localize(FUSO_ROTULO_HISTORICO).tz_convert(FUSO_LOCAL).tz_localize(None)
    if isinstance(rotulo, pd.Series):
        return rotulo.dt.tz_localize(FUSO_ROTULO_HISTORICO).dt.tz_convert(FUSO_LOCAL).dt.tz_localize(None)
    return rotulo.tz_localize(FUSO_ROTULO_HISTORICO).tz_convert(FUSO_LOCAL).tz_localize(None)
