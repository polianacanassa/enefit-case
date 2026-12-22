"""Lógica do painel sem Streamlit (testável): leitura dos parquets, filtros e métricas.

Formato dos arquivos: `resultados/FORMATO.md`. Cada `resultados/previsoes_<nome>.parquet` é uma fonte
de previsões (`baseline`, `modelo`). O custo em euros é reportado com e sem a hora de 4.000 €/MWh
(decisão 14 de `hipoteses/decisoes.md`).
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

PREFIXO = "previsoes_"
PRECO_PICO_EUR_MWH = 4000.0
COLUNAS = [
    "data", "hora", "condado", "is_business", "product_type", "is_consumption",
    "previsto_kwh", "real_kwh", "erro_kwh", "preco_eur_mwh", "erro_eur",
]


def listar_fontes(pasta: str | Path) -> dict[str, Path]:
    """`{nome: caminho}` dos `previsoes_<nome>.parquet` da pasta, em ordem alfabética."""
    arquivos = sorted(Path(pasta).glob(f"{PREFIXO}*.parquet"))
    return {a.stem[len(PREFIXO):]: a for a in arquivos}


def carregar(caminho: str | Path) -> pd.DataFrame:
    df = pd.read_parquet(caminho)
    faltam = [c for c in COLUNAS if c not in df.columns]
    if faltam:
        raise ValueError(f"{caminho}: colunas ausentes {faltam}")
    return df[COLUNAS]


def rotulo_segmento(is_business: int, product_type: int) -> str:
    return f"{'empresa' if is_business else 'residencial'} · produto {product_type}"


def filtrar(df: pd.DataFrame, condados=None, segmentos=None, consumo=None, inicio=None, fim=None) -> pd.DataFrame:
    """Aplica os filtros do painel. `None` não filtra.

    `segmentos`: lista de pares `(is_business, product_type)`; `consumo`: 1, 0 ou None (os dois).
    """
    m = pd.Series(True, index=df.index)
    if condados is not None:
        m &= df["condado"].isin(list(condados))
    if segmentos is not None:
        pares = pd.MultiIndex.from_frame(df[["is_business", "product_type"]])
        m &= pares.isin([tuple(p) for p in segmentos])
    if consumo is not None:
        m &= df["is_consumption"] == int(consumo)
    if inicio is not None:
        m &= df["data"] >= pd.Timestamp(inicio)
    if fim is not None:
        m &= df["data"] <= pd.Timestamp(fim)
    return df[m]


def metricas(df: pd.DataFrame) -> dict:
    """MAE em kWh e erro em euros (total, médio e total sem a hora de 4.000 €/MWh). Vazio devolve None."""
    if df.empty:
        return {"n": 0, "mae_kwh": None, "erro_eur_total": None, "erro_eur_medio": None, "erro_eur_total_sem_pico": None, "n_sem_preco": 0, "n_sem_real": 0}
    sem_pico = df.loc[df["preco_eur_mwh"] < PRECO_PICO_EUR_MWH, "erro_eur"].sum()
    return {
        "n": int(len(df)),
        "mae_kwh": float(df["erro_kwh"].abs().mean()),
        "erro_eur_total": float(df["erro_eur"].sum()),
        "erro_eur_medio": float(df["erro_eur"].mean()),
        "erro_eur_total_sem_pico": float(sem_pico),
        "n_sem_preco": int(df["preco_eur_mwh"].isna().sum()),
        "n_sem_real": int(df["real_kwh"].isna().sum()),
    }


def serie_previsto_real(df: pd.DataFrame, max_dias_horaria: int = 14) -> pd.DataFrame:
    """Soma previsto e real por hora (período curto) ou por dia (período longo), indexada por `momento`.

    Num momento que tem real, as linhas sem real ficam fora das duas somas (senão o previsto sai inflado). Num
    momento sem real nenhum, aparece só o previsto.
    """
    if df.empty:
        return pd.DataFrame(columns=["previsto_kwh", "real_kwh"])
    dias = (df["data"].max() - df["data"].min()).days + 1
    if dias <= max_dias_horaria:
        df = df.assign(momento=df["data"] + pd.to_timedelta(df["hora"], unit="h"))
    else:
        df = df.assign(momento=df["data"])
    com_real = df["real_kwh"].notna()
    df = df[com_real | ~com_real.groupby(df["momento"]).transform("any")]
    return df.groupby("momento")[["previsto_kwh", "real_kwh"]].sum(min_count=1).sort_index()


def comparar(fontes: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Métricas lado a lado, nas linhas em comum entre as fontes (para não premiar quem cobre menos)."""
    chave = ["data", "hora", "condado", "is_business", "product_type", "is_consumption"]
    comum = None
    for df in fontes.values():
        idx = pd.MultiIndex.from_frame(df[chave])
        comum = idx if comum is None else comum.intersection(idx)
    linhas = {}
    for nome, df in fontes.items():
        sub = df[pd.MultiIndex.from_frame(df[chave]).isin(comum)] if comum is not None else df
        linhas[nome] = metricas(sub)
    return pd.DataFrame(linhas).T
