"""Relógio dos dados nos atributos do modelo: nada de depois das 11h de D-1 entra."""
import numpy as np
import pandas as pd
import pytest

from dados.disponibilidade import disponivel_para, ultima_hora_historico
from modelo import atributos
from modelo.modelo import grade_do_dia

from conftest import DIA_DE_TROCA

DIAS_TESTADOS = [pd.Timestamp("2022-03-15"), DIA_DE_TROCA, pd.Timestamp("2022-04-05")]
LIXO = 1e9


def _envenenar(bases: dict, D: pd.Timestamp) -> dict:
    """Troca por lixo tudo o que NÃO existia às 11h de D-1 (alvo, histórico, previsão, cliente e neve)."""
    b = {k: v.copy() for k, v in bases.items()}
    b["alvo"].loc[b["alvo"]["datetime"] >= D - pd.Timedelta(days=1), "target"] = LIXO
    h = b["historico"]
    h.loc[h["datetime"] > ultima_hora_historico(D), ["temperature", "shortwave_radiation", "cloudcover_total"]] = LIXO
    p = b["previsao"]
    futuro = p["origin_datetime"].dt.normalize() >= D  # rodadas feitas em D ou depois
    p.loc[futuro, ["temperature", "direct_solar_radiation", "snowfall"]] = LIXO
    c = b["cliente"]
    c.loc[c["date"] > D - pd.Timedelta(days=2), ["installed_capacity", "eic_count"]] = LIXO
    n = b["neve"].astype({"com_neve": float})
    b["neve"] = n
    n.loc[n["dia"] > D, ["neve_acumulada_cm", "com_neve"]] = LIXO
    b["calendario"].loc[b["calendario"]["data"] > D, "feriado"] = True
    return b


def _bases_de_atributos(b: dict) -> dict:
    return {k: v for k, v in b.items() if k != "precos"}


@pytest.mark.parametrize("D", DIAS_TESTADOS)
def test_atributos_nao_mudam_quando_o_futuro_muda(bases, D):
    base = _bases_de_atributos(bases)
    grade = grade_do_dia(disponivel_para(D, base), D)
    completo = atributos.montar_atributos(base, grade)
    so_disponivel = atributos.montar_atributos(disponivel_para(D, base), grade)
    envenenado = atributos.montar_atributos(_envenenar(base, D), grade)
    pd.testing.assert_frame_equal(completo, so_disponivel)
    pd.testing.assert_frame_equal(completo, envenenado)
    assert np.isfinite(completo.select_dtypes("number").to_numpy(dtype=float)[~np.isnan(completo.to_numpy(dtype=float))]).all()


def test_o_teste_de_envenenamento_detecta_um_lag_de_24_horas(bases, monkeypatch):
    """Controle: com um lag de 24 h (vazamento) o mesmo teste falharia; sem isso ele não provaria nada."""
    D = pd.Timestamp("2022-03-15")
    base = _bases_de_atributos(bases)
    grade = grade_do_dia(disponivel_para(D, base), D)
    monkeypatch.setattr(atributos, "LAG_MINIMO_HORAS", 24)
    vaza = atributos.montar_atributos(base, grade, lags_horas=(24,))
    vaza_envenenado = atributos.montar_atributos(_envenenar(base, D), grade, lags_horas=(24,))
    assert not vaza["lag_24h"].equals(vaza_envenenado["lag_24h"])


def test_lag_menor_que_48_horas_e_recusado(bases):
    D = pd.Timestamp("2022-03-15")
    base = _bases_de_atributos(bases)
    with pytest.raises(ValueError, match="vazamento"):
        atributos.montar_atributos(base, grade_do_dia(disponivel_para(D, base), D), lags_horas=(24, 48))


def test_todos_os_lags_do_modelo_tem_pelo_menos_48_horas():
    assert min(atributos.LAGS_HORAS) >= 48 and min(atributos.LAGS_MEDIA_7D) >= 48


def test_nenhum_atributo_e_preco_nem_gas(bases):
    D = pd.Timestamp("2022-03-15")
    base = _bases_de_atributos(bases)
    X = atributos.montar_atributos(base, grade_do_dia(disponivel_para(D, base), D))
    proibidas = [c for c in X.columns if any(t in c.lower() for t in ("preco", "price", "euro", "gas", "eur"))]
    assert proibidas == []
    assert "precos" not in base  # o preço sequer é entregue ao construtor de atributos


def test_o_lag_de_48_horas_e_o_alvo_de_d_menos_2(bases):
    D = pd.Timestamp("2022-03-15")
    base = _bases_de_atributos(bases)
    grade = grade_do_dia(disponivel_para(D, base), D)
    X = atributos.montar_atributos(base, grade)
    a = base["alvo"].set_index(atributos.CHAVE + ["datetime"])["target"]
    esperado = [a.get((*r[atributos.CHAVE], r["datetime"] - pd.Timedelta(hours=48))) for _, r in grade.iterrows()]
    np.testing.assert_allclose(X["lag_48h"].to_numpy(dtype=float), np.array(esperado, dtype=float), rtol=1e-6)


def test_previsao_vem_so_da_rodada_da_vespera(bases):
    D = pd.Timestamp("2022-03-15")
    base = _bases_de_atributos(bases)
    grade = grade_do_dia(disponivel_para(D, base), D)
    X = atributos.montar_atributos(base, grade)
    assert X["prev_temperature"].max() < 50  # a rodada velha soma 99 °C e não pode entrar


def test_graus_dia_com_base_15_e_com_base_10(bases):
    D = pd.Timestamp("2022-03-15")
    base = _bases_de_atributos(bases)
    grade = grade_do_dia(disponivel_para(D, base), D)
    x15 = atributos.montar_atributos(base, grade, 15.0)
    x10 = atributos.montar_atributos(base, grade, 10.0)
    np.testing.assert_allclose(x15["graus_hora_prev"], np.clip(15.0 - x15["prev_temperature"], 0, None), rtol=1e-6)
    np.testing.assert_allclose(x10["graus_hora_prev"], np.clip(10.0 - x10["prev_temperature"], 0, None), rtol=1e-6)
    assert (x15["graus_dia_prev"] > x10["graus_dia_prev"]).any()


def test_a_correcao_de_fuso_so_muda_atributos_do_historico(bases):
    D = pd.Timestamp("2022-03-15")
    base = _bases_de_atributos(bases)
    deslocado = {**base, "historico": base["historico"].assign(
        datetime=lambda d: d["datetime"] + pd.Timedelta(hours=1))}
    grade = grade_do_dia(disponivel_para(D, base), D)
    a = atributos.montar_atributos(base, grade)
    b = atributos.montar_atributos(deslocado, grade)
    mudaram = [c for c in a.columns if not a[c].equals(b[c])]
    assert mudaram and all(c.startswith("hist_") or c == "graus_dia_d2_medido" for c in mudaram)


def test_dia_de_troca_nao_tem_a_hora_das_03h(bases):
    base = _bases_de_atributos(bases)
    g = grade_do_dia(disponivel_para(DIA_DE_TROCA, base), DIA_DE_TROCA)
    assert not (g["datetime"].dt.hour == 3).any() and g["datetime"].dt.hour.nunique() == 23
