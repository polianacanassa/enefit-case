"""Prova que `disponivel_para(D)` só devolve o que existia às 11h de D-1.

Dois tipos de prova:
1. Fronteira: a última linha aceita e a primeira recusada de cada base.
2. Invariância: trocar por lixo (ou apagar) tudo o que vem depois do corte não muda a saída. Se a função lesse
   qualquer informação posterior, a saída mudaria.
"""
import numpy as np
import pandas as pd
import pytest

from dados import disponibilidade as disp

D = pd.Timestamp("2022-06-10")
CORTE = pd.Timestamp("2022-06-09 11:00")  # 11h de D-1


def _bases():
    dias = pd.date_range("2022-06-01", "2022-06-14", freq="D")
    horas = pd.date_range("2022-06-01", "2022-06-14 23:00", freq="h")
    alvo = pd.DataFrame({"prediction_unit_id": 0, "datetime": horas, "target": 1.0})
    cliente = pd.DataFrame({"county": 0, "date": dias, "installed_capacity": 1.0})
    precos = pd.DataFrame({"forecast_date": horas, "origin_date": horas - pd.Timedelta(days=1), "euros_per_mwh": 1.0})
    gas = pd.DataFrame({"forecast_date": dias, "origin_date": dias - pd.Timedelta(days=1), "lowest_price_per_mwh": 1.0})
    historico = pd.DataFrame({"county": 0, "datetime": horas, "temperature": 1.0})
    # rodadas diárias às 02h, 48 h cada uma
    linhas = []
    for o in pd.date_range("2022-06-05 02:00", "2022-06-13 02:00", freq="D"):
        f = pd.date_range(o + pd.Timedelta(hours=1), periods=48, freq="h")
        linhas.append(pd.DataFrame({"county": 0, "origin_datetime": o, "hours_ahead": range(1, 49),
                                    "forecast_datetime": f, "temperature": 1.0}))
    previsao = pd.concat(linhas, ignore_index=True)
    calendario = pd.DataFrame({"data": dias, "feriado": False})
    neve = pd.DataFrame({"county": 0, "dia": dias, "neve_acumulada_cm": 0.0})
    return {"alvo": alvo, "cliente": cliente, "precos": precos, "gas": gas, "historico": historico,
            "previsao": previsao, "calendario": calendario, "neve": neve}


def test_corte_e_11h_de_d_menos_1():
    assert disp.corte(D) == CORTE


def test_alvo_vai_ate_as_23h_de_d_menos_2():
    s = disp.disponivel_para(D, _bases())["alvo"]
    assert s["datetime"].max() == pd.Timestamp("2022-06-08 23:00")


def test_cliente_foto_de_d_menos_2():
    s = disp.disponivel_para(D, _bases())["cliente"]
    assert s["date"].max() == pd.Timestamp("2022-06-08")


def test_precos_vao_ate_as_23h_de_d_menos_1_pelo_rotulo_original():
    s = disp.disponivel_para(D, _bases())["precos"]
    assert s["forecast_date"].max() == pd.Timestamp("2022-06-09 23:00")
    assert s["origin_date"].max() == pd.Timestamp("2022-06-08 23:00")  # publicados em D-2


def test_gas_vai_ate_d_menos_1():
    s = disp.disponivel_para(D, _bases())["gas"]
    assert s["forecast_date"].max() == pd.Timestamp("2022-06-09")
    assert s["origin_date"].max() == pd.Timestamp("2022-06-08")


def test_historico_vai_ate_as_10h_de_d_menos_1_inclusive():
    s = disp.disponivel_para(D, _bases())["historico"]
    assert s["datetime"].max() == pd.Timestamp("2022-06-09 10:00")
    assert pd.Timestamp("2022-06-09 11:00") not in set(s["datetime"])


def test_previsao_so_da_rodada_de_d_menos_1_e_so_o_dia_d():
    s = disp.disponivel_para(D, _bases())["previsao"]
    assert (s["origin_datetime"] == pd.Timestamp("2022-06-09 02:00")).all()
    assert (s["forecast_datetime"].dt.normalize() == D).all()
    assert s["hours_ahead"].between(22, 45).all() and len(s) == 24
    assert s["origin_datetime"].max() <= CORTE


def test_calendario_e_neve_ate_d():
    s = disp.disponivel_para(D, _bases())
    assert s["calendario"]["data"].max() == D and s["neve"]["dia"].max() == D


def _estraga_depois_do_corte(bases):
    """Troca por lixo os valores de tudo que está depois do que D pode ver e acrescenta linhas do futuro."""
    b = {k: v.copy() for k, v in bases.items()}
    b["alvo"].loc[b["alvo"].datetime >= D - pd.Timedelta(days=1), "target"] = 1e9
    b["cliente"].loc[b["cliente"].date > D - pd.Timedelta(days=2), "installed_capacity"] = 1e9
    b["precos"].loc[b["precos"].forecast_date >= D, "euros_per_mwh"] = 1e9
    b["gas"].loc[b["gas"].forecast_date >= D, "lowest_price_per_mwh"] = 1e9
    b["historico"].loc[b["historico"].datetime > pd.Timestamp("2022-06-09 10:00"), "temperature"] = 1e9
    # rodadas de D-2 e anteriores: lixo; rodada de D (saiu depois do corte): lixo e fora da seleção
    p = b["previsao"]
    p.loc[p.origin_datetime != pd.Timestamp("2022-06-09 02:00"), "temperature"] = 1e9
    b["calendario"].loc[b["calendario"].data > D, "feriado"] = True
    b["neve"].loc[b["neve"].dia > D, "neve_acumulada_cm"] = 1e9
    return b


@pytest.mark.parametrize("base", ["alvo", "cliente", "precos", "gas", "historico", "previsao", "calendario", "neve"])
def test_trocar_o_futuro_por_lixo_nao_muda_a_saida(base):
    bases = _bases()
    limpo = disp.disponivel_para(D, bases)[base]
    estragado = disp.disponivel_para(D, _estraga_depois_do_corte(bases))[base]
    pd.testing.assert_frame_equal(limpo.reset_index(drop=True), estragado.reset_index(drop=True))


def test_apagar_o_futuro_nao_muda_a_saida():
    bases = _bases()
    completo = disp.disponivel_para(D, bases)
    cortado = {
        "alvo": bases["alvo"][bases["alvo"].datetime < D - pd.Timedelta(days=1)],
        "historico": bases["historico"][bases["historico"].datetime <= pd.Timestamp("2022-06-09 10:00")],
        "precos": bases["precos"][bases["precos"].forecast_date < D],
        "previsao": bases["previsao"][bases["previsao"].origin_datetime <= CORTE],
    }
    sem_futuro = disp.disponivel_para(D, cortado)
    for k, v in cortado.items():
        pd.testing.assert_frame_equal(completo[k].reset_index(drop=True), sem_futuro[k].reset_index(drop=True))


@pytest.mark.parametrize("dia", pd.date_range("2022-06-06", "2022-06-14", freq="D"))
def test_nenhuma_base_passa_do_limite_em_nenhum_dia(dia):
    s = disp.disponivel_para(dia, _bases())
    corte = disp.corte(dia)
    assert s["alvo"]["datetime"].max() < corte.normalize()
    assert s["historico"]["datetime"].max() <= corte - pd.Timedelta(hours=1)
    assert s["precos"]["origin_date"].max() < corte.normalize()
    assert s["previsao"]["origin_datetime"].max() <= corte


def test_selecao_da_previsao_em_dias_de_troca_de_horario():
    # outono: a rodada de D-1 tem 25 linhas em D (03h repetida); primavera: 23 (sem 03h).
    def rodada(o, horas):
        return pd.DataFrame({"origin_datetime": pd.Timestamp(o), "hours_ahead": range(len(horas)),
                             "forecast_datetime": pd.to_datetime(horas)})
    outono = rodada("2022-10-29 02:00", ["2022-10-30 02:00", "2022-10-30 03:00", "2022-10-30 03:00", "2022-10-30 04:00"])
    antiga = rodada("2022-10-28 02:00", ["2022-10-30 02:00"])
    s = disp.disponivel_para("2022-10-30", {"previsao": pd.concat([outono, antiga])})["previsao"]
    assert len(s) == 4 and (s["origin_datetime"] == pd.Timestamp("2022-10-29 02:00")).all()
