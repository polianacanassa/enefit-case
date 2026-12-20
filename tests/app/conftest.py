import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[2]
for p in (RAIZ, RAIZ / "app", RAIZ / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))


def previsoes_sinteticas(fator_erro=1.0, dias=3, condados=(0, 1), seed=0):
    """DataFrame no formato de resultados/FORMATO.md, com preço de 100 €/MWh e uma hora de 4.000 €/MWh."""
    rng = np.random.default_rng(seed)
    linhas = []
    for d in pd.date_range("2022-06-01", periods=dias):
        for h in range(24):
            for c in condados:
                for bus, prod in ((0, 1), (1, 3)):
                    for cons in (0, 1):
                        real = float(rng.uniform(10, 100))
                        prev = real + fator_erro * float(rng.uniform(-5, 5))
                        linhas.append((d, h, c, bus, prod, cons, prev, real))
    df = pd.DataFrame(linhas, columns=["data", "hora", "condado", "is_business", "product_type", "is_consumption", "previsto_kwh", "real_kwh"])
    for c in ("hora", "condado", "is_business", "product_type", "is_consumption"):
        df[c] = df[c].astype("int8")
    df["erro_kwh"] = df["previsto_kwh"] - df["real_kwh"]
    df["preco_eur_mwh"] = 100.0
    df.loc[(df["data"] == df["data"].min()) & (df["hora"] == 18), "preco_eur_mwh"] = 4000.0
    df["erro_eur"] = df["erro_kwh"].abs() * df["preco_eur_mwh"] / 1000
    return df


@pytest.fixture
def pasta_resultados(tmp_path):
    previsoes_sinteticas(fator_erro=1.0).to_parquet(tmp_path / "previsoes_baseline.parquet", index=False)
    return tmp_path
