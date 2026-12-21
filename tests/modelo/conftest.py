"""Bases sintéticas pequenas para os testes do modelo (sem `data/`).

41 dias (2022-03-01 a 2022-04-10) cobrem a troca de horário de 27/03/2022 (sem 03h). Dois condados, dois
segmentos por condado e consumo/produção, valores determinísticos.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

DIAS = pd.date_range("2022-03-01", "2022-04-10", freq="D")
DIA_DE_TROCA = pd.Timestamp("2022-03-27")
SEGMENTOS = [(0, 0, 1), (1, 1, 3)]  # (county, is_business, product_type)


def _horas(dia: pd.Timestamp) -> list[pd.Timestamp]:
    return [dia + pd.Timedelta(hours=h) for h in range(24) if not (h == 3 and dia == DIA_DE_TROCA)]


def construir_bases() -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(7)
    alvo, cliente, hist, prev, neve = [], [], [], [], []
    for dia in DIAS:
        for c, b, p in SEGMENTOS:
            cliente.append({"county": c, "is_business": b, "product_type": p, "date": dia,
                            "installed_capacity": 100.0 * (p + c), "eic_count": 10 + c})
            for cons in (0, 1):
                for h in _horas(dia):
                    base = 50 + 10 * c + 30 * cons + 40 * max(0, np.sin((h.hour - 6) / 24 * 2 * np.pi)) * (1 - cons)
                    alvo.append({"county": c, "is_business": b, "product_type": p, "is_consumption": cons,
                                 "datetime": h, "target": float(base + rng.normal(0, 3))})
        for c in (0, 1):
            neve.append({"county": c, "dia": dia, "neve_obs_cm": 0.0, "neve_prev_cm": 0.0, "horas_previsao": 24,
                         "neve_acumulada_cm": float(c), "com_neve": bool(c)})
            for h in _horas(dia):
                hist.append({"county": c, "datetime": h, "temperature": float(5 + c + 0.1 * h.hour),
                             "shortwave_radiation": float(max(0, 300 * np.sin((h.hour - 6) / 24 * 2 * np.pi))),
                             "cloudcover_total": 0.5, "hora_repetida": False})
                for origem, extra in ((dia - pd.Timedelta(days=1) + pd.Timedelta(hours=2), 0.0),
                                      (dia - pd.Timedelta(days=2) + pd.Timedelta(hours=2), 99.0)):  # a 2ª é a rodada velha
                    prev.append({"county": c, "origin_datetime": origem, "hours_ahead": 1, "forecast_datetime": h,
                                 "temperature": float(4 + c + 0.1 * h.hour + extra), "dewpoint": 1.0,
                                 "cloudcover_high": 0.1, "cloudcover_low": 0.1, "cloudcover_mid": 0.1,
                                 "cloudcover_total": 0.3, "10_metre_u_wind_component": 3.0,
                                 "10_metre_v_wind_component": 4.0,
                                 "direct_solar_radiation": float(max(0, 250 * np.sin((h.hour - 6) / 24 * 2 * np.pi))),
                                 "surface_solar_radiation_downwards": 120.0, "snowfall": 0.0,
                                 "total_precipitation": 0.0, "n_estacoes": 3, "media_nacional": False,
                                 "hora_repetida": False})
    cal = pd.DataFrame({"data": DIAS, "dia_semana": DIAS.dayofweek, "fim_de_semana": DIAS.dayofweek >= 5,
                        "feriado": False, "nome_feriado": "", "vespera_feriado": False, "versao_holidays": "0.111"})
    precos = pd.DataFrame({"datetime": [h for d in DIAS for h in _horas(d)]})
    precos["preco_eur_mwh"] = 80.0 + (precos["datetime"].dt.hour * 2.0)
    return {"alvo": pd.DataFrame(alvo), "cliente": pd.DataFrame(cliente), "historico": pd.DataFrame(hist),
            "previsao": pd.DataFrame(prev), "calendario": cal, "neve": pd.DataFrame(neve), "precos": precos}


@pytest.fixture(scope="module")
def bases() -> dict[str, pd.DataFrame]:
    return construir_bases()
