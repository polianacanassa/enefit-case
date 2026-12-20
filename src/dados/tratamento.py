"""Tratamento de cada base, aplicando hipoteses/decisoes.md.

Cada função devolve (tabela tratada, contagens). As contagens alimentam docs/tratamento.md.
"""
from __future__ import annotations

import pandas as pd

from enefit.tratamento_precos import alinhar_precos_hora_local

COLUNAS_RADIACAO_PREVISTA = ["direct_solar_radiation", "surface_solar_radiation_downwards"]
FUSO_ROTULO_HISTORICO = "Etc/GMT-3"  # UTC+3 fixo (a sigla do tz database tem o sinal invertido)
FUSO_LOCAL = "Europe/Tallinn"


def tratar_alvo(alvo: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """H02: descarta os `target` nulos, que só existem às 03:00 dos quatro dias de troca de horário.

    Falha se houver nulo em outra hora (os dados teriam mudado e o descarte deixaria de ser a troca de horário).
    """
    nulos = alvo[alvo["target"].isna()]
    fora = nulos[nulos["datetime"].dt.hour != 3]
    if len(fora):
        raise ValueError(f"{len(fora)} alvos nulos fora das 03:00; não são a troca de horário")
    if alvo.duplicated(["prediction_unit_id", "is_consumption", "datetime"]).any():
        raise ValueError("chave (prediction_unit_id, is_consumption, datetime) duplicada no alvo")
    por_dia = nulos["datetime"].dt.strftime("%Y-%m-%d").value_counts().sort_index().to_dict()
    saida = alvo[alvo["target"].notna()].reset_index(drop=True)
    return saida, {"linhas_entrada": len(alvo), "alvos_nulos_descartados": len(nulos),
                   "nulos_por_dia": por_dia, "linhas_saida": len(saida)}


def tratar_cliente(cliente: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Sem alteração de valores; só confere que a chave (county, is_business, product_type, date) é única."""
    if cliente.duplicated(["county", "is_business", "product_type", "date"]).any():
        raise ValueError("chave duplicada em client.csv")
    return cliente.copy(), {"linhas_entrada": len(cliente), "linhas_saida": len(cliente)}


def tratar_gas(gas: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Sem alteração de valores; confere `forecast_date` único e `origin_date` = `forecast_date` − 1 dia."""
    if gas["forecast_date"].duplicated().any():
        raise ValueError("forecast_date duplicado em gas_prices.csv")
    if not ((gas["forecast_date"] - gas["origin_date"]) == pd.Timedelta(days=1)).all():
        raise ValueError("origin_date de gas_prices.csv não é forecast_date − 1 dia")
    return gas.copy(), {"linhas_entrada": len(gas), "linhas_saida": len(gas)}


def tratar_precos(precos: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """H02/H27: soma 1 h ao `forecast_date` (CET/CEST → hora local da Estônia), o ano todo.

    Todas as linhas são deslocadas; nenhuma é descartada. As colunas originais permanecem, porque a
    disponibilidade (relógio dos dados) continua a da linha original.
    """
    from enefit.tratamento_precos import verificar_premissa

    ausentes = verificar_premissa(precos)
    saida = alinhar_precos_hora_local(precos, validar=False)
    return saida, {"linhas_entrada": len(precos), "linhas_deslocadas_1h": len(saida),
                   "horas_ausentes_primavera": [str(h) for h in ausentes],
                   "linhas_hora_troca_outono": int(saida["hora_troca"].sum()), "linhas_saida": len(saida)}


def tratar_historico(historico: pd.DataFrame, mapa: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """H01: o rótulo de hora é UTC+3 fixo; converte para a hora local (Europe/Tallinn).

    - `datetime_rotulo` guarda o rótulo original; `datetime` passa a ser a hora local (sem fuso no valor).
    - No horário padrão (UTC+2) a hora local é o rótulo menos 1 h; no verão (UTC+3) é igual ao rótulo.
    - Linhas que repetem (estação, hora) são descartadas por inteiro: as 448 da hora repetida do outono
      (2 por estação e por troca) e as 4 duplicadas já no CSV bruto (2022-11-12 15:00, valores diferentes).
      Na primavera a hora local 03:00 não existe e fica sem linha.
    """
    from . import clima

    n = len(historico)
    h = historico.rename(columns={"datetime": "datetime_rotulo"}).copy()
    chave_bruta = ["datetime_rotulo", "latitude", "longitude"]
    dup_bruta = h.duplicated(chave_bruta, keep=False)
    h["datetime"] = (h["datetime_rotulo"].dt.tz_localize(FUSO_ROTULO_HISTORICO)
                     .dt.tz_convert(FUSO_LOCAL).dt.tz_localize(None))
    deslocadas = int((h["datetime"] != h["datetime_rotulo"]).sum())
    dup_local = h.duplicated(["datetime", "latitude", "longitude"], keep=False)
    dup_outono = dup_local & ~dup_bruta
    h = h[~dup_local].reset_index(drop=True)
    grade = pd.date_range(h["datetime"].min(), h["datetime"].max(), freq="h")
    ausentes = grade.difference(pd.DatetimeIndex(h["datetime"].unique()))
    h = clima.anexar_condado(h, mapa)
    contagens = {"linhas_entrada": n, "linhas_deslocadas_pela_conversao": deslocadas,
                 "pct_deslocadas": round(100 * deslocadas / n, 1),
                 "linhas_duplicadas_no_csv_bruto_descartadas": int(dup_bruta.sum()),
                 "linhas_hora_repetida_outono_descartadas": int(dup_outono.sum()),
                 "horas_locais_ausentes": [str(x) for x in ausentes], "linhas_saida": len(h)}
    return h, contagens


def tratar_previsao(previsao: pd.DataFrame, mapa: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Tratamento da previsão (`forecast_weather.csv`).

    - H13: radiação prevista negativa truncada em zero (`direct_solar_radiation` e
      `surface_solar_radiation_downwards`). Os 2 valores nulos da radiação não são imputados.
    - Chaves duplicadas: dentro de uma rodada (`origin_datetime`), a hora local repetida do outono aparece duas
      vezes com valores diferentes (`hours_ahead` distintos, mesmo `forecast_datetime`). Descartadas por
      inteiro, como no histórico e no alvo (o alvo é nulo nessa hora).
    - Coordenadas arredondadas a 0,1° antes do mapeamento estação → condado.
    """
    from . import clima

    n = len(previsao)
    if previsao.duplicated(["latitude", "longitude", "origin_datetime", "hours_ahead"]).any():
        raise ValueError("chave (latitude, longitude, origin_datetime, hours_ahead) duplicada na previsão")
    p = previsao.copy()
    negativos = {c: int((p[c] < 0).sum()) for c in COLUNAS_RADIACAO_PREVISTA}
    for c in COLUNAS_RADIACAO_PREVISTA:
        p[c] = p[c].clip(lower=0)
    dup = p.duplicated(["latitude", "longitude", "origin_datetime", "forecast_datetime"], keep=False)
    n_dup = int(dup.sum())
    chaves_dup = int(p[dup].drop_duplicates(["latitude", "longitude", "origin_datetime", "forecast_datetime"]).shape[0])
    p = p[~dup].reset_index(drop=True)
    p = clima.anexar_condado(p, mapa)
    return p, {"linhas_entrada": n, "radiacao_negativa_truncada": negativos,
               "radiacao_nula_mantida": int(p["surface_solar_radiation_downwards"].isna().sum()),
               "linhas_hora_repetida_descartadas": n_dup, "chaves_repetidas": chaves_dup,
               "linhas_saida": len(p)}
