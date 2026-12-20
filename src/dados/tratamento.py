"""Tratamento de cada base, aplicando hipoteses/decisoes.md.

Cada função devolve (tabela tratada, contagens). As contagens alimentam docs/tratamento.md.
"""
from __future__ import annotations

import pandas as pd

from enefit.tratamento_precos import alinhar_precos_hora_local

from .fuso import rotulo_para_local

COLUNAS_RADIACAO_PREVISTA = ["direct_solar_radiation", "surface_solar_radiation_downwards"]
# Precipitação prevista (m de água equivalente): também tem ruído numérico negativo, no mesmo padrão da radiação (decisão 14).
COLUNAS_PRECIPITACAO_PREVISTA = ["snowfall", "total_precipitation"]
COLUNAS_TRUNCADAS_EM_ZERO = COLUNAS_RADIACAO_PREVISTA + COLUNAS_PRECIPITACAO_PREVISTA


def _ultimo_domingo(ano: int, mes: int) -> pd.Timestamp:
    ultimo = pd.Timestamp(year=ano, month=mes, day=31 if mes in (3, 10) else 30)
    return (ultimo - pd.Timedelta(days=(ultimo.day_of_week + 1) % 7)).normalize()


def _e_dia_de_troca(dia: pd.Timestamp) -> bool:
    """Último domingo de março ou de outubro (troca de horário da UE)."""
    return dia.month in (3, 10) and dia.normalize() == _ultimo_domingo(dia.year, dia.month)


def _marcar_hora_repetida(df: pd.DataFrame, chave: list[str], ordem: str) -> pd.DataFrame:
    """Acrescenta `ocorrencia` (1, 2) e `hora_repetida` às linhas que repetem a chave local (hora repetida do outono).

    A ordem é a do instante real (`ordem`), então `ocorrencia` 1 é a primeira vez que o relógio marca aquela hora.
    """
    df["ocorrencia"] = (df.sort_values(ordem).groupby(chave).cumcount() + 1).astype("int8")
    df["hora_repetida"] = df.groupby(chave)["ocorrencia"].transform("size") > 1
    return df


def tratar_alvo(alvo: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """H02: descarta os `target` nulos, que só existem às 03:00 dos quatro dias de troca de horário.

    Falha se houver nulo fora das 03:00 ou em dia que não seja o último domingo de março ou de outubro (os dados
    teriam mudado e o descarte deixaria de ser a troca de horário).
    """
    nulos = alvo[alvo["target"].isna()]
    fora = nulos[(nulos["datetime"].dt.hour != 3) | ~nulos["datetime"].dt.normalize().map(_e_dia_de_troca).astype(bool)]
    if len(fora):
        raise ValueError(f"{len(fora)} alvos nulos fora das 03:00 de um dia de troca de horário")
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
    - Hora repetida do outono: os rótulos 03:00 e 04:00 (UTC+3) são instantes distintos e viram a mesma 03:00 local.
      Nenhuma é descartada (decisão 1: a escolha B "não descarta nenhum registro"). As duas ficam com
      `hora_repetida` = True e `ocorrencia` 1 e 2; a chave única é (estação, `datetime`, `ocorrencia`). Quem junta
      com o alvo por hora local deve usar só `hora_repetida` = False (o alvo dessa hora é nulo e foi descartado).
    - Na primavera a hora local 03:00 não existe e fica sem linha.
    - Única exceção, que não é troca de horário: as linhas repetidas já no CSV bruto (mesmo rótulo e estação, valores
      diferentes) são descartadas por inteiro, porque não há critério para escolher uma delas.
    """
    from . import clima

    n = len(historico)
    h = historico.rename(columns={"datetime": "datetime_rotulo"}).copy()
    dup_bruta = h.duplicated(["datetime_rotulo", "latitude", "longitude"], keep=False)
    h["datetime"] = rotulo_para_local(h["datetime_rotulo"])
    deslocadas = int((h["datetime"] != h["datetime_rotulo"]).sum())
    h = h[~dup_bruta].reset_index(drop=True)
    h = _marcar_hora_repetida(h, ["latitude", "longitude", "datetime"], "datetime_rotulo")
    grade = pd.date_range(h["datetime"].min(), h["datetime"].max(), freq="h")
    ausentes = grade.difference(pd.DatetimeIndex(h["datetime"].unique()))
    h = clima.anexar_condado(h, mapa)
    contagens = {"linhas_entrada": n, "linhas_deslocadas_pela_conversao": deslocadas,
                 "pct_deslocadas": round(100 * deslocadas / n, 1),
                 "linhas_duplicadas_no_csv_bruto_descartadas": int(dup_bruta.sum()),
                 "linhas_hora_repetida_outono_mantidas": int(h["hora_repetida"].sum()),
                 "horas_locais_ausentes": [str(x) for x in ausentes], "linhas_saida": len(h)}
    return h, contagens


def tratar_previsao(previsao: pd.DataFrame, mapa: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Tratamento da previsão (`forecast_weather.csv`).

    - H13: radiação prevista negativa truncada em zero (`direct_solar_radiation` e
      `surface_solar_radiation_downwards`). Os 2 valores nulos da radiação não são imputados.
    - Decisão 14 (QA do PR-02): `snowfall` e `total_precipitation` previstos, também com ruído numérico negativo
      (mínimos de −3,8e-6 e −1,5e-5 m), truncados em zero antes da média por condado, no mesmo padrão da radiação.
      O histórico não tem negativos nessas colunas (nem em `rain` nem nas radiações). Nenhum `com_neve` muda com a truncagem (docs/tratamento.md).
    - Chaves repetidas: dentro de uma rodada (`origin_datetime`), a hora local repetida do outono aparece duas
      vezes com valores diferentes (`hours_ahead` distintos, mesmo `forecast_datetime`). São instantes distintos,
      então nenhuma linha é descartada: ficam com `hora_repetida` = True e `ocorrencia` 1 e 2. A chave única
      é (estação, `origin_datetime`, `hours_ahead`).
    - Coordenadas arredondadas a 0,1° antes do mapeamento estação → condado.
    """
    from . import clima

    n = len(previsao)
    if previsao.duplicated(["latitude", "longitude", "origin_datetime", "hours_ahead"]).any():
        raise ValueError("chave (latitude, longitude, origin_datetime, hours_ahead) duplicada na previsão")
    p = previsao.copy()
    negativos = {c: int((p[c] < 0).sum()) for c in COLUNAS_TRUNCADAS_EM_ZERO}
    for c in COLUNAS_TRUNCADAS_EM_ZERO:
        p[c] = p[c].clip(lower=0)
    p = _marcar_hora_repetida(p, ["latitude", "longitude", "origin_datetime", "forecast_datetime"], "hours_ahead")
    n_rep = int(p["hora_repetida"].sum())
    p = clima.anexar_condado(p, mapa)
    return p, {"linhas_entrada": n, "negativos_truncados_em_zero": negativos,
               "radiacao_nula_mantida": int(p["surface_solar_radiation_downwards"].isna().sum()),
               "linhas_hora_repetida_mantidas": n_rep, "chaves_repetidas": n_rep // 2,
               "linhas_saida": len(p)}
