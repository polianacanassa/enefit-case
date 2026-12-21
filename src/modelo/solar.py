"""Posição do sol e duração do dia: atributos astronômicos, determinísticos e conhecidos com antecedência.

Dependem só da data, da hora e da latitude/longitude média da Estônia, então não carregam informação do futuro
do alvo nem do clima. A elevação ajuda a produção (horas de sol) e a duração do dia é o controle pedido na
decisão 6 de `hipoteses/decisoes.md` (H24: temperatura e duração do dia andam juntas no inverno).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

LATITUDE = 58.6
LONGITUDE = 25.0
FUSO = "Europe/Tallinn"


def _declinacao_e_equacao_do_tempo(dia_do_ano: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    b = np.radians(360.0 / 365.0 * (dia_do_ano - 81))
    declinacao = np.radians(23.44) * np.sin(b)
    equacao_min = 9.87 * np.sin(2 * b) - 7.53 * np.cos(b) - 1.5 * np.sin(b)
    return declinacao, equacao_min


def elevacao_solar(datetime_local: pd.Series) -> np.ndarray:
    """Elevação do sol (graus) no meio da hora `datetime_local` (hora local da Estônia, sem fuso).

    O horário local é convertido para UTC com o calendário oficial (troca de horário incluída); a hora que não
    existe na primavera é empurrada para a frente e a repetida do outono usa a primeira ocorrência.
    """
    meio = datetime_local + pd.Timedelta(minutes=30)
    utc = meio.dt.tz_localize(FUSO, ambiguous=True, nonexistent="shift_forward").dt.tz_convert("UTC")
    dia = utc.dt.dayofyear.to_numpy()
    hora_utc = (utc.dt.hour + utc.dt.minute / 60.0).to_numpy()
    decl, eq = _declinacao_e_equacao_do_tempo(dia)
    angulo_horario = np.radians(15.0 * (hora_utc + LONGITUDE / 15.0 + eq / 60.0 - 12.0))
    lat = np.radians(LATITUDE)
    seno = np.sin(lat) * np.sin(decl) + np.cos(lat) * np.cos(decl) * np.cos(angulo_horario)
    return np.degrees(np.arcsin(np.clip(seno, -1, 1)))


def duracao_do_dia(dia: pd.Series) -> np.ndarray:
    """Horas entre o nascer e o pôr do sol na latitude da Estônia, para cada data."""
    decl, _ = _declinacao_e_equacao_do_tempo(dia.dt.dayofyear.to_numpy())
    lat = np.radians(LATITUDE)
    cos_h = np.clip(-np.tan(lat) * np.tan(decl), -1, 1)
    return 2.0 * np.degrees(np.arccos(cos_h)) / 15.0
