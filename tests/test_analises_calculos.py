"""Testes dos cálculos das análises de negócio (PR-05), com tabelas sintéticas pequenas."""
import pandas as pd
import pytest

from analises import calculos as c


def _train(linhas):
    return pd.DataFrame(linhas, columns=["datetime", "is_consumption", "target"]).assign(datetime=lambda d: pd.to_datetime(d.datetime))


def test_razao_producao_consumo_mensal():
    tr = _train([("2022-05-01 10:00", 1, 100.0), ("2022-05-02 10:00", 1, 100.0), ("2022-05-01 12:00", 0, 84.0),
                 ("2022-06-01 10:00", 1, 50.0), ("2022-06-01 12:00", 0, 50.0)])
    r = c.razao_producao_consumo_mensal(tr)
    assert r[pd.Period("2022-05")] == pytest.approx(0.42)
    assert r[pd.Period("2022-06")] == pytest.approx(1.0)


def test_capacidade_mw_por_data_separa_residencial_e_empresas():
    cl = pd.DataFrame({"date": pd.to_datetime(["2022-01-01"] * 3 + ["2022-01-02"] * 3), "is_business": [0, 0, 1, 0, 0, 1],
                       "installed_capacity": [1000.0, 500.0, 2500.0, 1000.0, 700.0, 2500.0]})
    mw = c.capacidade_mw_por_data(cl)
    assert mw.loc["2022-01-01", "residencial"] == pytest.approx(1.5)
    assert mw.loc["2022-01-01", "empresas"] == pytest.approx(2.5)
    assert mw.loc["2022-01-02", "total"] == pytest.approx(4.2)


def test_capacidade_mw_sem_empresas_nao_quebra():
    cl = pd.DataFrame({"date": pd.to_datetime(["2022-01-01"]), "is_business": [0], "installed_capacity": [2000.0]})
    mw = c.capacidade_mw_por_data(cl)
    assert mw.total.iloc[0] == pytest.approx(2.0) and mw.empresas.iloc[0] == 0.0


def test_consumo_por_ponto_usa_foto_de_d_menos_2():
    seg = dict(county=0, is_business=0, product_type=1)
    tr = pd.DataFrame([dict(seg, datetime=pd.Timestamp("2022-01-10 00:00"), is_consumption=1, target=30.0),
                       dict(seg, datetime=pd.Timestamp("2022-01-10 01:00"), is_consumption=1, target=30.0),
                       dict(seg, datetime=pd.Timestamp("2022-01-10 01:00"), is_consumption=0, target=999.0)])
    cl = pd.DataFrame([dict(seg, date=pd.Timestamp("2022-01-08"), eic_count=10, installed_capacity=1.0),   # foto de D-2 do dia 10
                       dict(seg, date=pd.Timestamp("2022-01-10"), eic_count=999, installed_capacity=1.0)])  # foto errada, não pode ser usada
    out = c.consumo_por_ponto_mensal(tr, cl)
    assert out.loc[pd.Period("2022-01"), 0] == pytest.approx(6.0)   # (30+30) kWh ÷ 10 pontos; produção fica de fora


def test_perfil_horario_e_fracao_de_dias_com_venda():
    linhas = []
    for dia, prod_meio in (("2023-05-01", 80.0), ("2023-05-02", 10.0)):
        for h in range(24):
            linhas.append((f"{dia} {h:02d}:00", 1, 50.0))
            linhas.append((f"{dia} {h:02d}:00", 0, prod_meio if 11 <= h <= 14 else 0.0))
    tr = _train(linhas)
    perfil = c.perfil_horario_posicao_liquida(tr, "2023-05")
    assert perfil[12] == pytest.approx(50.0 - 45.0)    # média de (50−80) e (50−10): −30 e +40 → +5
    assert perfil[3] == pytest.approx(50.0)
    assert c.fracao_dias_com_venda(tr, "2023-05") == pytest.approx(0.5)   # só o dia 1 vende; o dia 2 só compra


def test_variacao_percentual():
    assert c.variacao_percentual(612.2, 520.3) == pytest.approx(-15.0, abs=0.05)
