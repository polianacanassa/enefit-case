"""Cálculos reutilizáveis das análises de negócio (PR-05).

Funções puras sobre tabelas do pandas: nada lê `data/` aqui. A leitura fica em `gerar_analises.py`.
Convenções: `train.csv` com `datetime` na hora local da Estônia, `target` em kWh e alvos nulos já descartados (H02, H14);
`client.csv` em kW (`installed_capacity`) e número de pontos de medição (`eic_count`).
"""
import pandas as pd

CHAVE_SEGMENTO = ["county", "is_business", "product_type"]


def razao_producao_consumo_mensal(tr: pd.DataFrame) -> pd.Series:
    """Produção total dividida pelo consumo total de cada mês (0,42 = a produção cobre 42% do consumo)."""
    mes = tr.datetime.dt.to_period("M")
    soma = tr.groupby([mes, "is_consumption"]).target.sum().unstack()
    return (soma[0] / soma[1]).rename("razao")


def capacidade_mw_por_data(cl: pd.DataFrame) -> pd.DataFrame:
    """Capacidade instalada da carteira (MW) por data, total e por tipo de cliente (colunas `total`, `residencial`, `empresas`)."""
    kw = cl.groupby(["date", "is_business"]).installed_capacity.sum().unstack(fill_value=0.0)
    mw = pd.DataFrame({"residencial": kw.get(0, 0.0), "empresas": kw.get(1, 0.0)}) / 1000.0
    mw["total"] = mw.residencial + mw.empresas
    return mw


def consumo_por_ponto_mensal(tr: pd.DataFrame, cl: pd.DataFrame) -> pd.DataFrame:
    """Consumo diário médio (kWh) por ponto de medição, por mês e tipo de cliente.

    Para cada segmento e dia, os pontos vêm da foto do `client.csv` de D-2 (o dia D usa a foto de `date = D − 2`).
    O valor do mês é a soma do consumo dividida pela soma dos pontos, sobre os dias do mês.
    Colunas do resultado: 0 (residencial) e 1 (empresas).
    """
    cons = tr[tr.is_consumption == 1].copy()
    cons["dia"] = cons.datetime.dt.normalize()
    por_dia = cons.groupby(CHAVE_SEGMENTO + ["dia"]).target.sum().reset_index()
    foto = cl.assign(dia=cl.date + pd.Timedelta(days=2))[CHAVE_SEGMENTO + ["dia", "eic_count"]]
    x = por_dia.merge(foto, on=CHAVE_SEGMENTO + ["dia"], how="inner")
    g = x.groupby([x.dia.dt.to_period("M"), "is_business"])[["target", "eic_count"]].sum()
    return (g.target / g.eic_count).unstack()


def perfil_horario_posicao_liquida(tr: pd.DataFrame, mes: str) -> pd.Series:
    """Posição líquida média (consumo − produção, kWh por hora) por hora do dia, para um mês (ex.: "2023-05").

    Positiva = a carteira compra; negativa = vende (H20). Soma todas as unidades presentes em cada hora.
    """
    x = tr[tr.datetime.dt.to_period("M") == pd.Period(mes)]
    por_hora = x.groupby(["datetime", "is_consumption"]).target.sum().unstack()
    liq = por_hora[1] - por_hora[0]
    return liq.groupby(liq.index.hour).mean()


def fracao_dias_com_venda(tr: pd.DataFrame, mes: str, horas=(11, 12, 13, 14)) -> float:
    """Fração dos dias do mês com posição líquida negativa (venda) em pelo menos uma das `horas` (H20: 11h–14h)."""
    x = tr[tr.datetime.dt.to_period("M") == pd.Period(mes)]
    por_hora = x.groupby(["datetime", "is_consumption"]).target.sum().unstack()
    liq = (por_hora[1] - por_hora[0])
    liq = liq[liq.index.hour.isin(horas)]
    return float((liq.groupby(liq.index.normalize()).min() < 0).mean())


def variacao_percentual(antes: float, depois: float) -> float:
    """Variação (depois ÷ antes − 1) em %."""
    return 100.0 * (depois / antes - 1.0)
