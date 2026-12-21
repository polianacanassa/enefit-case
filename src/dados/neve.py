"""Atributo de neve acumulada (decisão 10: H04 confirmada, o atributo entra no modelo).

Definição (a mesma fixada antes do teste da H04, `hipoteses/resultados/H04-neve-paineis.md`), por condado e dia D:
  neve acumulada = neve observada (`snowfall` do histórico, cm, hora local) desde o dia seguinte ao último dia com
                   temperatura máxima acima de 0 °C nos 7 dias anteriores (ou desde D-7 se não houve degelo)
                   até D-1 às 10h, mais a neve prevista para D (`snowfall` da previsão, m de água equivalente,
                   × 1000 = cm de neve, razão 10:1, suposição da H04).
  A temperatura máxima de D-1 usa só as horas até 10h. Se o último degelo foi em D-1, a neve observada é zero.
  "Com neve" = acumulada ≥ 1,0 cm (limiar fixado na H04; sensibilidades 0,2 e 3,0 cm).

Relógio dos dados: só entram o histórico com rótulo até D-1 10h (`data_block_id` de D) e a rodada de D-1 da previsão,
a mesma regra de `disponibilidade.disponivel_para`.

Diferenças em relação ao script da H04:
- O corte do observado é o rótulo de D-1 10h, que é 09h LOCAL no horário padrão (o script da H04 usava 10h locais, o
  que deixava entrar a hora de rótulo 11h, ainda não disponível). No verão não muda.
- Dias com menos ou mais de 24 horas previstas (troca de horário) somam o que existe (lá ficavam sem neve prevista);
  `horas_previsao` informa quantas horas entraram (23 na primavera, 25 no outono).
- Na hora local repetida do outono, a neve observada soma as duas ocorrências e a temperatura usa o máximo.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .disponibilidade import UM_DIA, previsao_da_vespera, ultima_hora_historico

LIMIAR_CM = 1.0
DIAS_DEGELO = 7
CM_POR_M_AGUA = 1000.0  # m de água equivalente → cm de neve, razão 10:1


def neve_prevista_por_dia(previsao_condado: pd.DataFrame) -> pd.DataFrame:
    """Neve prevista (cm) para o dia D por condado, só da rodada de D-1. Colunas: county, dia, neve_prev_cm, horas_previsao."""
    p = previsao_condado[previsao_da_vespera(previsao_condado)].copy()
    p["dia"] = p["forecast_datetime"].dt.normalize()
    p["neve_prev_cm"] = p["snowfall"] * CM_POR_M_AGUA
    g = p.groupby(["county", "dia"])
    saida = g["neve_prev_cm"].sum().to_frame()
    saida["horas_previsao"] = g.size().astype("int16")
    return saida.reset_index()


def neve_acumulada(historico_condado: pd.DataFrame, previsao_condado: pd.DataFrame) -> pd.DataFrame:
    """Tabela county, dia, neve_obs_cm, neve_prev_cm, horas_previsao, neve_acumulada_cm, com_neve.

    `historico_condado` precisa de county, datetime (hora local, pode repetir no outono), temperature e snowfall; `previsao_condado`,
    de county, origin_datetime, forecast_datetime e snowfall.
    """
    prev = neve_prevista_por_dia(previsao_condado)
    dias = pd.date_range(historico_condado["datetime"].min().normalize() + UM_DIA,
                         prev["dia"].max(), freq="D")
    ultima_hora = {D: ultima_hora_historico(D) for D in dias}
    linhas = []
    for c, g in historico_condado.groupby("county"):
        g = g.groupby("datetime").agg(temperature=("temperature", "max"), snowfall=("snowfall", "sum"))
        idx = pd.date_range(g.index.min().normalize(), dias[-1] + pd.Timedelta(hours=23), freq="h")
        g = g.reindex(idx)
        neve = g["snowfall"].fillna(0.0).to_numpy()
        temp = g["temperature"].to_numpy()
        for D in dias:
            i_d = int((D - idx[0]) / pd.Timedelta(hours=1))
            ate = int((ultima_hora[D] - idx[0]) / pd.Timedelta(hours=1))  # rótulo de D-1 10h, inclusive
            degelo = None
            for k in range(1, DIAS_DEGELO + 1):
                ini = i_d - 24 * k
                fim = ini + 24 if k > 1 else ate + 1
                if ini < 0:
                    break
                janela = temp[ini:fim]
                if np.isfinite(janela).any() and np.nanmax(janela) > 0:
                    degelo = k
                    break
            desde = i_d - 24 * ((degelo - 1) if degelo else DIAS_DEGELO)
            acumulado = 0.0 if degelo == 1 else float(neve[max(desde, 0):ate + 1].sum())
            linhas.append((c, D, acumulado))
    obs = pd.DataFrame(linhas, columns=["county", "dia", "neve_obs_cm"])
    obs["county"] = obs["county"].astype("int8")
    prev["county"] = prev["county"].astype("int8")
    saida = obs.merge(prev, on=["county", "dia"], how="left", validate="1:1")
    saida["neve_prev_cm"] = saida["neve_prev_cm"].fillna(0.0)
    saida["horas_previsao"] = saida["horas_previsao"].fillna(0).astype("int16")
    saida["neve_acumulada_cm"] = saida["neve_obs_cm"] + saida["neve_prev_cm"]
    saida["com_neve"] = saida["neve_acumulada_cm"] >= LIMIAR_CM
    return saida
