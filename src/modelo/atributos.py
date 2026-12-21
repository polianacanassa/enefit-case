"""Atributos do modelo, todos dentro do relógio dos dados (CLAUDE.md).

Para prever o dia D só existe o que estava disponível às 11h de D-1. Cada grupo de atributos, e por quê cabe:

| Grupo                   | Fonte                                   | Disponível porque                                          |
|-------------------------|-----------------------------------------|------------------------------------------------------------|
| lags do alvo            | `alvo` na hora t-k, k >= 48 h           | o alvo vai até D-2 (23h); lag de 48 h de (D, h) é (D-2, h) |
| capacidade e pontos     | `cliente`, última foto com data <= D-2  | foto de D-2 (H10)                                          |
| clima previsto de D     | `previsao` (rodada de D-1)              | só o dia D da rodada de D-1 (H16: radiação também no consumo) |
| clima medido (lag)      | `historico` na hora t-48 h              | o histórico chega até D-1 10h (rótulo); D-2 inteiro existe |
| graus-dia               | temperatura prevista de D e medida D-2  | derivados das duas fontes acima                            |
| feriado, fim de semana  | `calendario`                            | calendário oficial, conhecido com antecedência (H11)       |
| neve                    | `neve` (por condado e dia)              | já calculada só com histórico <= D-1 10h e previsão (H04)  |
| posição do sol          | data, hora, latitude                    | astronomia, sem dado do futuro                             |

O preço do mercado do dia NUNCA é atributo: ele só entra na avaliação (H14, `validacao.metricas`).

Os lags do alvo são deslocamentos de pelo menos `LAG_MINIMO_HORAS` (48 h) sobre a hora da linha, e é essa
construção que garante o relógio; `tests/modelo/` prova com dados envenenados depois do corte que nenhum atributo
muda quando o futuro muda, e que um lag de 24 h (vazamento) seria detectado.

A hora do alvo é a hora local sem fuso (`datetime` do `train.csv`): todo dia tem 24 posições, e a das 03h dos
dias de troca de horário fica vazia (H02). Por isso um deslocamento de k horas na matriz é sempre k horas de relógio.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from dados import clima
from dados.disponibilidade import previsao_da_vespera
from validacao.janelas import LAG_MINIMO_HORAS

from . import solar

SEGMENTO = ["county", "is_business", "product_type"]
CHAVE = SEGMENTO + ["is_consumption"]
T0 = pd.Timestamp("2021-09-01")
UM_DIA = pd.Timedelta(days=1)
LAGS_HORAS = (48, 72, 96, 120, 144, 168, 192, 336)
LAGS_MEDIA_7D = tuple(range(48, 48 + 24 * 7, 24))  # mesma hora de D-2 a D-8
BASE_GRAUS_DIA = 15.0  # °C (H24, decisão 12)

COLUNAS_PREVISAO = [
    "temperature", "dewpoint", "cloudcover_total", "cloudcover_low", "cloudcover_mid", "cloudcover_high",
    "direct_solar_radiation", "surface_solar_radiation_downwards", "snowfall", "total_precipitation",
]
COLUNAS_HISTORICO = ["temperature", "shortwave_radiation", "cloudcover_total"]


def _t(dt: pd.Series) -> np.ndarray:
    """Posição da hora na grade horária corrida (a hora local sem fuso tem sempre 24 posições por dia)."""
    return ((dt - T0) // pd.Timedelta(hours=1)).to_numpy().astype(np.int64)


def _lag(matriz: np.ndarray, u: np.ndarray, t: np.ndarray, k: int) -> np.ndarray:
    ok = (u >= 0) & (t - k >= 0)
    saida = np.full(len(u), np.nan)
    saida[ok] = matriz[u[ok], t[ok] - k]
    return saida


def _media_de(colunas: list[np.ndarray]) -> np.ndarray:
    pilha = np.vstack(colunas)
    n = np.sum(~np.isnan(pilha), axis=0)
    soma = np.nansum(pilha, axis=0)
    return np.where(n > 0, soma / np.maximum(n, 1), np.nan)


def _atributos_do_alvo(alvo: pd.DataFrame, g: pd.DataFrame, lags: tuple[int, ...]) -> dict[str, np.ndarray]:
    unid = pd.concat([alvo[CHAVE], g[CHAVE]]).drop_duplicates().reset_index(drop=True)
    unid["u"] = np.arange(len(unid))
    outro = unid.rename(columns={"u": "u_outro"}).assign(is_consumption=lambda d: 1 - d["is_consumption"])
    unid = unid.merge(outro, on=CHAVE, how="left")
    unid["u_outro"] = unid["u_outro"].fillna(-1).astype(int)
    u = g[CHAVE].merge(unid, on=CHAVE, how="left")["u"].to_numpy()
    uo = g[CHAVE].merge(unid, on=CHAVE, how="left")["u_outro"].to_numpy()
    t = _t(g["datetime"])
    a = alvo.merge(unid[CHAVE + ["u"]], on=CHAVE, how="inner")
    ta = _t(a["datetime"])
    n_dias = int(max(ta.max(initial=0), t.max(initial=0)) // 24) + 1
    matriz = np.full((len(unid), n_dias * 24), np.nan)
    matriz[a["u"].to_numpy(), ta] = a["target"].to_numpy()
    por_dia = matriz.reshape(len(unid), n_dias, 24)
    soma_dia = np.nansum(por_dia, axis=2)
    n_dia = np.sum(~np.isnan(por_dia), axis=2)

    saida: dict[str, np.ndarray] = {}
    for k in lags:
        saida[f"lag_{k}h"] = _lag(matriz, u, t, k)
    saida["media_7d_mesma_hora"] = _media_de([_lag(matriz, u, t, k) for k in LAGS_MEDIA_7D])
    d = t // 24
    ok = d - 2 >= 0
    media_d2 = np.full(len(u), np.nan)
    soma = soma_dia[u[ok], d[ok] - 2]
    cont = n_dia[u[ok], d[ok] - 2]
    media_d2[ok] = np.where(cont > 0, soma / np.maximum(cont, 1), np.nan)
    saida["media_dia_d2"] = media_d2
    saida["lag_48h_outro_tipo"] = _lag(matriz, uo, t, 48)
    return saida


def montar_atributos(bases: dict[str, pd.DataFrame], grade: pd.DataFrame, base_graus_dia: float = BASE_GRAUS_DIA,
                     lags_horas: tuple[int, ...] = LAGS_HORAS) -> pd.DataFrame:
    """Atributos de cada linha da `grade` (colunas `CHAVE` e `datetime`). Mantém a ordem e o número de linhas.

    `bases` traz: `alvo`, `cliente`, `historico` (por condado e hora local), `previsao` (por condado, todas as
    rodadas), `calendario`, `neve`. O dia D de cada linha é a data de `datetime`.
    """
    if min(lags_horas) < LAG_MINIMO_HORAS:
        raise ValueError(f"lag de {min(lags_horas)} h < {LAG_MINIMO_HORAS} h: vazamento (alvo só vai até D-2)")
    g = grade[CHAVE + ["datetime"]].reset_index(drop=True)
    dt = g["datetime"]
    dia = dt.dt.normalize()
    X = pd.DataFrame({c: g[c].to_numpy() for c in CHAVE})
    X["hora"] = dt.dt.hour.to_numpy()
    X["dia_semana"] = dt.dt.dayofweek.to_numpy()
    X["mes"] = dt.dt.month.to_numpy()
    X["elevacao_solar"] = solar.elevacao_solar(dt)
    X["duracao_dia_h"] = solar.duracao_do_dia(dia)

    for nome, valores in _atributos_do_alvo(bases["alvo"], g, lags_horas).items():
        X[nome] = valores

    # capacidade e número de pontos: última foto com data <= D-2 (H10)
    c = bases["cliente"][SEGMENTO + ["date", "installed_capacity", "eic_count"]].sort_values("date")
    pares = pd.DataFrame({**{k: g[k] for k in SEGMENTO}, "dia": dia}).drop_duplicates().reset_index(drop=True)
    pares["date"] = pares["dia"] - 2 * UM_DIA
    pares = pares.sort_values("date")
    foto = pd.merge_asof(pares, c, on="date", by=SEGMENTO, direction="backward")
    foto = foto[SEGMENTO + ["dia", "installed_capacity", "eic_count"]]
    cap = clima.juntar(pd.DataFrame({**{k: g[k] for k in SEGMENTO}, "dia": dia}), foto, SEGMENTO + ["dia"])
    X["installed_capacity"] = cap["installed_capacity"].to_numpy()
    X["eic_count"] = cap["eic_count"].to_numpy()

    # clima previsto de D: só a rodada da véspera, e só a primeira ocorrência da hora local (sem a repetida do outono)
    p = bases["previsao"]
    p = p[previsao_da_vespera(p) & ~p["hora_repetida"]].copy()
    p["datetime"] = p["forecast_datetime"]
    p["vento"] = np.hypot(p["10_metre_u_wind_component"], p["10_metre_v_wind_component"])
    cols_prev = COLUNAS_PREVISAO + ["vento"]
    prev = clima.juntar(pd.DataFrame({"county": g["county"], "datetime": dt}), p[["county", "datetime"] + cols_prev],
                        ["county", "datetime"])
    for col in cols_prev:
        X[f"prev_{col}"] = prev[col].to_numpy()
    p["dia"] = p["datetime"].dt.normalize()
    agg = p.groupby(["county", "dia"]).agg(prev_temp_media_dia=("temperature", "mean"),
                                          prev_temp_min_dia=("temperature", "min"),
                                          prev_rad_total_dia=("surface_solar_radiation_downwards", "sum")).reset_index()
    ag = clima.juntar(pd.DataFrame({"county": g["county"], "dia": dia}), agg, ["county", "dia"])
    for col in ["prev_temp_media_dia", "prev_temp_min_dia", "prev_rad_total_dia"]:
        X[col] = ag[col].to_numpy()

    # clima medido, deslocado 48 h (H01: a hora do histórico depende da correção de fuso aplicada às `bases`)
    h = bases["historico"]
    if "hora_repetida" in h.columns:
        h = h[~h["hora_repetida"]]
    desloc = h[["county", "datetime"] + COLUNAS_HISTORICO].copy()
    desloc["datetime"] = desloc["datetime"] + pd.Timedelta(hours=LAG_MINIMO_HORAS)
    desloc = desloc.rename(columns={c: f"hist_{c}_lag48h" for c in COLUNAS_HISTORICO})
    hh = clima.juntar(pd.DataFrame({"county": g["county"], "datetime": dt}), desloc, ["county", "datetime"])
    for c in COLUNAS_HISTORICO:
        X[f"hist_{c}_lag48h"] = hh[f"hist_{c}_lag48h"].to_numpy()
    dh = h.assign(dia=h["datetime"].dt.normalize() + 2 * UM_DIA).groupby(["county", "dia"]).agg(
        hist_temp_media_d2=("temperature", "mean")).reset_index()
    dd = clima.juntar(pd.DataFrame({"county": g["county"], "dia": dia}), dh, ["county", "dia"])
    X["hist_temp_media_d2"] = dd["hist_temp_media_d2"].to_numpy()

    # graus-dia (H24, base 15 °C): hora prevista, dia previsto e dia D-2 medido
    X["graus_hora_prev"] = np.clip(base_graus_dia - X["prev_temperature"], 0, None)
    X["graus_dia_prev"] = np.clip(base_graus_dia - X["prev_temp_media_dia"], 0, None)
    X["graus_dia_d2_medido"] = np.clip(base_graus_dia - X["hist_temp_media_d2"], 0, None)

    # calendário (H11) e neve (H04)
    cal = bases["calendario"][["data", "feriado", "vespera_feriado", "fim_de_semana"]].rename(columns={"data": "dia"})
    k = clima.juntar(pd.DataFrame({"dia": dia}), cal, ["dia"])
    for col in ["feriado", "vespera_feriado", "fim_de_semana"]:
        X[col] = k[col].astype("float32").to_numpy()
    nv = bases["neve"][["county", "dia", "neve_acumulada_cm", "com_neve"]]
    n = clima.juntar(pd.DataFrame({"county": g["county"], "dia": dia}), nv, ["county", "dia"])
    X["neve_acumulada_cm"] = n["neve_acumulada_cm"].to_numpy()
    X["com_neve"] = n["com_neve"].astype("float32").to_numpy()

    for col in X.columns:
        if X[col].dtype == np.float64:
            X[col] = X[col].astype(np.float32)
    return X
