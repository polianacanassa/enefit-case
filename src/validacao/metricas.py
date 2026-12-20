"""Métricas: MAE em kWh e erro em euros. O preço de D entra só aqui, na avaliação."""
from __future__ import annotations

import pandas as pd

from .leitura import SEGMENTO


def adicionar_erros(previsoes: pd.DataFrame, precos: pd.DataFrame) -> pd.DataFrame:
    """Acrescenta `erro_kwh` (previsto − real), `preco_eur_mwh` e `erro_eur` = |erro_kwh| × preço ÷ 1000.

    Alvo em kWh e preço em €/MWh (H14): kWh × €/MWh ÷ 1000 = €. Hora sem preço fica com NaN em euros.
    Com preço negativo (29 horas nos dados) o `erro_eur` sai negativo: é custo líquido, não valor absoluto.
    """
    if precos["datetime"].duplicated().any():
        raise ValueError("preços com datetime duplicado")
    df = previsoes.merge(precos, on="datetime", how="left")
    df["erro_kwh"] = df["previsto_kwh"] - df["real_kwh"]
    df["erro_eur"] = df["erro_kwh"].abs() * df["preco_eur_mwh"] / 1000
    return df


# H15: a hora de 4.000 €/MWh (2022-08-17, 18h local) fica nos dados; o custo é reportado com e sem ela.
PRECO_PICO_EUR_MWH = 4000.0


def _resumo(g: pd.DataFrame) -> pd.Series:
    return pd.Series(
        dtype=object,
        data={
            "n": len(g),
            "mae_kwh": g["erro_kwh"].abs().mean(),
            "erro_eur_medio": g["erro_eur"].mean(),
            "erro_eur_total": g["erro_eur"].sum(),
            "erro_eur_total_sem_pico": g.loc[g["preco_eur_mwh"] < PRECO_PICO_EUR_MWH, "erro_eur"].sum(),
            "n_sem_preco": int(g["erro_eur"].isna().sum()),
        }
    )


def calcular_metricas(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """MAE geral, por `is_consumption`, por segmento (e por janela)."""
    return {
        "geral": _resumo(df).to_frame().T,
        "por_is_consumption": df.groupby("is_consumption").apply(_resumo, include_groups=False).reset_index(),
        "por_segmento": df.groupby(SEGMENTO + ["is_consumption"]).apply(_resumo, include_groups=False).reset_index(),
        "por_janela": df.groupby("janela").apply(_resumo, include_groups=False).reset_index(),
    }
