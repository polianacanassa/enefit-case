"""Leitura mínima do `train.csv` (provisória: o PR-04 troca por `src/dados/`).

Descarta as linhas com `target` nulo (528 linhas dos dias de troca de horário, decisão 3 de
`hipoteses/decisoes.md`, H02). Não corrige mais nada.
"""
from __future__ import annotations

import pandas as pd

SEGMENTO = ["county", "is_business", "product_type"]
CHAVE = SEGMENTO + ["is_consumption"]
COLUNAS = CHAVE + ["datetime", "target"]


def ler_alvo(caminho: str) -> pd.DataFrame:
    """Lê `train.csv` e devolve só as colunas de chave, `datetime` e `target` (kWh, H14), sem nulos."""
    df = pd.read_csv(caminho, usecols=COLUNAS, parse_dates=["datetime"])
    df = df[COLUNAS].dropna(subset=["target"])
    if df.duplicated(CHAVE + ["datetime"]).any():
        raise ValueError("train.csv com (segmento, is_consumption, datetime) duplicado")
    return df.sort_values(CHAVE + ["datetime"], ignore_index=True)


def ler_precos(caminho: str) -> pd.DataFrame:
    """Preços €/MWh por hora local (`datetime`), só para a avaliação, nunca como atributo.

    Usa o alinhamento de hora decidido na H27 (+1 h no `forecast_date`).
    """
    from enefit.tratamento_precos import alinhar_precos_hora_local

    p = alinhar_precos_hora_local(pd.read_csv(caminho, parse_dates=["forecast_date", "origin_date"]))
    return p.rename(columns={"datetime_local": "datetime", "euros_per_mwh": "preco_eur_mwh"})[
        ["datetime", "preco_eur_mwh"]
    ]
