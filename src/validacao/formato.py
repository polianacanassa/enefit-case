"""Formato de `resultados/previsoes_baseline.parquet` (usado pelo PR-04 e pelo painel).

Uma linha por (dia, hora, segmento, is_consumption). Documentação das colunas em `resultados/FORMATO.md`.
"""
from __future__ import annotations

import pandas as pd

COLUNAS_SAIDA = [
    "data", "hora", "condado", "is_business", "product_type", "is_consumption",
    "previsto_kwh", "real_kwh", "erro_kwh", "preco_eur_mwh", "erro_eur",
]


CHAVE_SAIDA = ["data", "hora", "condado", "is_business", "product_type", "is_consumption"]


def para_formato_saida(df: pd.DataFrame) -> pd.DataFrame:
    """Converte o resultado de `adicionar_erros` para as colunas fixas do arquivo."""
    s = pd.DataFrame(
        {
            "data": df["datetime"].dt.normalize(),
            "hora": df["datetime"].dt.hour.astype("int8"),
            "condado": df["county"].astype("int8"),
            "is_business": df["is_business"].astype("int8"),
            "product_type": df["product_type"].astype("int8"),
            "is_consumption": df["is_consumption"].astype("int8"),
            "previsto_kwh": df["previsto_kwh"].astype("float64"),
            "real_kwh": df["real_kwh"].astype("float64"),
            "erro_kwh": df["erro_kwh"].astype("float64"),
            "preco_eur_mwh": df["preco_eur_mwh"].astype("float64"),
            "erro_eur": df["erro_eur"].astype("float64"),
        }
    )
    return s.sort_values(CHAVE_SAIDA, ignore_index=True)


def validar_formato(s: pd.DataFrame) -> None:
    """Levanta ValueError se o DataFrame não segue o formato (colunas, ordem, tipos, faixas, chave única)."""
    if list(s.columns) != COLUNAS_SAIDA:
        raise ValueError(f"colunas {list(s.columns)} != {COLUNAS_SAIDA}")
    if not pd.api.types.is_datetime64_any_dtype(s["data"]) or (s["data"] != s["data"].dt.normalize()).any():
        raise ValueError("`data` deve ser datetime à meia-noite")
    for c in ["hora", "condado", "is_business", "product_type", "is_consumption"]:
        if not pd.api.types.is_integer_dtype(s[c]):
            raise ValueError(f"`{c}` deve ser inteira")
    for c in ["previsto_kwh", "real_kwh", "erro_kwh", "preco_eur_mwh", "erro_eur"]:
        if not pd.api.types.is_float_dtype(s[c]):
            raise ValueError(f"`{c}` deve ser float")
    if not s["hora"].between(0, 23).all():
        raise ValueError("`hora` fora de 0–23")
    if not s["is_consumption"].isin([0, 1]).all() or not s["is_business"].isin([0, 1]).all():
        raise ValueError("`is_consumption` e `is_business` devem ser 0/1")
    if s["previsto_kwh"].isna().any():
        raise ValueError("previsto_kwh não aceita nulo")
    # dia sem alvo (previsão em produção): `real_kwh` e `erro_kwh` ficam nulos, e só juntos
    if (s["real_kwh"].isna() != s["erro_kwh"].isna()).any():
        raise ValueError("real_kwh e erro_kwh só podem ser nulos juntos (dia sem alvo)")
    com_alvo = s["real_kwh"].notna()
    if not ((s.loc[com_alvo, "previsto_kwh"] - s.loc[com_alvo, "real_kwh"]) - s.loc[com_alvo, "erro_kwh"]).abs().le(1e-9).all():
        raise ValueError("erro_kwh deve ser previsto_kwh − real_kwh")
    ok = s["preco_eur_mwh"].notna() & com_alvo
    esperado = s["erro_kwh"].abs() * s["preco_eur_mwh"] / 1000
    if not (s.loc[ok, "erro_eur"] - esperado[ok]).abs().le(1e-9).all() or s.loc[~ok, "erro_eur"].notna().any():
        raise ValueError("erro_eur deve ser |erro_kwh| × preco_eur_mwh ÷ 1000 (nulo sem preço ou sem alvo)")
    if s.duplicated(CHAVE_SAIDA).any():
        raise ValueError("chave (data, hora, segmento, is_consumption) duplicada")
    # compara sem o índice: um subconjunto ordenado (filtrado pelo PR-04 ou pelo painel) continua válido
    if not s[CHAVE_SAIDA].reset_index(drop=True).equals(s[CHAVE_SAIDA].sort_values(CHAVE_SAIDA, ignore_index=True)):
        raise ValueError("linhas fora de ordem pela chave (data, hora, condado, is_business, product_type, is_consumption)")


def gravar(s: pd.DataFrame, caminho: str) -> None:
    validar_formato(s)
    s.to_parquet(caminho, index=False)
