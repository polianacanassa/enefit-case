"""O que existe às 11h de D-1 para prever o dia D (relógio dos dados, tabela do CLAUDE.md).

| Base       | Disponível para prever D                                              |
|------------|-----------------------------------------------------------------------|
| alvo       | até D-2 (todas as horas de D-2)                                       |
| cliente    | fotos até D-2                                                         |
| precos     | preços horários até D-1 (`forecast_date` ≤ D-1, publicados em D-2)   |
| gas        | até D-1 (`forecast_date` ≤ D-1, publicado em D-2)                     |
| historico  | rótulo até D-1 às 10h (= `data_block_id` ≤ o de D); a janela mais recente é D-2 11h a D-1 10h |
| previsao   | só a rodada de D-1, linhas cujo `forecast_datetime` cai no dia D      |

Escolhas de leitura da tabela:
- Preços e gás: a seleção usa as colunas originais (`forecast_date` e `origin_date`), nunca `datetime_local`:
  a linha de 23:00 CET de D-1 vira 00:00 local de D, mas foi publicada com D-1.
- Histórico: a disponibilidade é definida pelo RÓTULO bruto (UTC+3 fixo), não pela hora local: no arquivo, todo
  rótulo entre D-2 11h e D-1 10h chega no `data_block_id` de D. Como hora local = rótulo − 1 h no horário padrão, o
  corte "rótulo ≤ D-1 10h" vira "hora local ≤ D-1 09h" no inverno e "≤ D-1 10h" no verão (`ultima_hora_historico`).
  Inclui tudo que veio antes da janela de 24 h, porque esses dados chegaram em dias anteriores.
- Previsão: rodada de D-1 = `origin_datetime` no dia D-1. Selecionar por data de `forecast_datetime` dá
  `hours_ahead` 22–45 no verão e 23–46 no horário padrão (a rodada sai à 01:00 de nov a mar e às 02:00 de abr a
  out); nos dias de troca, 23–45 na primavera (sem 03:00) e 22–46 no outono (03:00 repetida). Selecionar
  por `hours_ahead` 22–45 (CLAUDE.md) erraria no horário padrão; por isso a seleção é pela data (docs/tratamento.md).
"""
from __future__ import annotations

import pandas as pd

from .fuso import rotulo_para_local

UM_DIA = pd.Timedelta(days=1)
HORA_DE_CORTE = pd.Timedelta(hours=11)


def corte(dia: pd.Timestamp) -> pd.Timestamp:
    """Instante da previsão de D: 11h de D-1."""
    return pd.Timestamp(dia).normalize() - UM_DIA + HORA_DE_CORTE


def ultimo_rotulo_historico(dia: pd.Timestamp) -> pd.Timestamp:
    """Último rótulo (UTC+3 fixo) do histórico disponível para D: 10h de D-1 (data_block_id de D)."""
    return corte(dia) - pd.Timedelta(hours=1)


def ultima_hora_historico(dia: pd.Timestamp) -> pd.Timestamp:
    """Última hora LOCAL do histórico disponível para D: o rótulo de D-1 10h convertido (09h no inverno, 10h no verão)."""
    return rotulo_para_local(ultimo_rotulo_historico(dia))


def previsao_da_vespera(previsao: pd.DataFrame) -> pd.Series:
    """Máscara das linhas cuja rodada saiu no dia anterior ao dia previsto (`origin` = `forecast` − 1 dia)."""
    return previsao["origin_datetime"].dt.normalize() == previsao["forecast_datetime"].dt.normalize() - UM_DIA


def disponivel_para(dia: str | pd.Timestamp, bases: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Recorta cada base ao que estava disponível às 11h de D-1 para prever o dia `dia`.

    `bases` usa as chaves da tabela acima, com as colunas das tabelas tratadas; chaves ausentes são ignoradas.
    Devolve cópias. Não consulta nada além do argumento, então não há como usar um dado posterior ao corte
    sem que ele esteja em `bases`, e mesmo assim ele é filtrado.
    """
    D = pd.Timestamp(dia).normalize()
    d1, d2 = D - UM_DIA, D - 2 * UM_DIA
    saida: dict[str, pd.DataFrame] = {}
    if "alvo" in bases:
        a = bases["alvo"]
        saida["alvo"] = a[a["datetime"] < d1].copy()  # até 23:00 de D-2
    if "cliente" in bases:
        c = bases["cliente"]
        saida["cliente"] = c[c["date"] <= d2].copy()
    for nome in ("precos", "gas"):
        if nome in bases:
            p = bases[nome]
            saida[nome] = p[(p["forecast_date"] < D) & (p["origin_date"] < d1)].copy()
    if "historico" in bases:
        h = bases["historico"]
        saida["historico"] = h[h["datetime"] <= ultima_hora_historico(D)].copy()
    if "previsao" in bases:
        f = bases["previsao"]
        m = previsao_da_vespera(f) & (f["forecast_datetime"].dt.normalize() == D)
        saida["previsao"] = f[m].copy()
    if "calendario" in bases:
        k = bases["calendario"]
        saida["calendario"] = k[k["data"] <= D].copy()
    if "neve" in bases:
        n = bases["neve"]
        saida["neve"] = n[n["dia"] <= D].copy()
    return saida
