"""Testes do calendário de feriados e do atributo de neve acumulada."""
import pandas as pd

from dados import calendario, neve


def test_calendario_marca_feriados_e_vesperas_da_estonia():
    c = calendario.tabela_calendario("2022-12-22", "2023-01-02").set_index("data")
    assert c.loc["2022-12-25", "feriado"] and c.loc["2022-12-24", "feriado"]
    assert c.loc["2022-12-23", "vespera_feriado"] and not c.loc["2022-12-23", "feriado"]
    assert c.loc["2022-12-31", "vespera_feriado"]  # 01/01 é feriado
    assert not c.loc["2022-12-28", "feriado"]
    assert c.loc["2022-12-24", "nome_feriado"]
    assert (c["versao_holidays"] != "").all()


def test_calendario_vespera_de_31_dez_olha_o_ano_seguinte():
    c = calendario.tabela_calendario("2022-12-31", "2022-12-31")
    assert bool(c["vespera_feriado"].iloc[0])


def test_calendario_conta_21_feriados_no_periodo_dos_dados():
    c = calendario.tabela_calendario("2021-09-02", "2023-05-31")
    assert int(c["feriado"].sum()) == 21  # os 21 do resultado da H11


def _hist(inicio, horas, temp, neve_cm):
    idx = pd.date_range(inicio, periods=horas, freq="h")
    return pd.DataFrame({"county": 0, "datetime": idx, "temperature": temp, "snowfall": neve_cm})


def _prev(dia, neve_m, origem=None):
    dia = pd.Timestamp(dia)
    origem = pd.Timestamp(origem) if origem is not None else dia - pd.Timedelta(days=1) + pd.Timedelta(hours=2)
    idx = pd.date_range(dia, periods=24, freq="h")
    return pd.DataFrame({"county": 0, "origin_datetime": origem, "forecast_datetime": idx, "snowfall": neve_m})


def _linha(tab, dia):
    return tab[tab["dia"] == pd.Timestamp(dia)].iloc[0]


def test_neve_acumula_ate_as_10h_de_d1_mais_a_previsao_de_d():
    # 10 dias de frio (-5 °C) com 0,1 cm por hora; previsão de 0,001 m por hora em D (0,001 × 1000 × 24 h = 24 cm).
    h = _hist("2022-01-01", 24 * 10, -5.0, 0.1)
    p = pd.concat([_prev(d, 0.001 if d == pd.Timestamp("2022-01-10") else 0.0)
                   for d in pd.date_range("2022-01-02", "2022-01-10")])
    t = neve.neve_acumulada(h, p)
    r = _linha(t, "2022-01-10")
    # observado: D-7 (03/01 00h) até o rótulo de 09/01 10h, que no inverno é 09h local = 6 dias + 10 h = 154 h × 0,1
    assert abs(r["neve_obs_cm"] - 15.4) < 1e-9
    assert abs(r["neve_prev_cm"] - 24.0) < 1e-9 and r["horas_previsao"] == 24
    assert r["com_neve"]


def test_degelo_em_d1_zera_a_neve_observada():
    h = _hist("2022-01-01", 24 * 5, -5.0, 0.1)
    h.loc[h.datetime == "2022-01-04 08:00", "temperature"] = 2.0  # degelo antes das 10h de D-1
    t = neve.neve_acumulada(h, pd.concat([_prev("2022-01-05", 0.0)]))
    assert _linha(t, "2022-01-05")["neve_obs_cm"] == 0.0
    assert not _linha(t, "2022-01-05")["com_neve"]


def test_neve_nao_usa_observacao_depois_das_10h_de_d1_nem_rodada_antiga():
    h = _hist("2022-01-01", 24 * 6, -5.0, 0.1)
    p = pd.concat([_prev("2022-01-05", 0.0001), _prev("2022-01-05", 0.5, origem="2022-01-03 02:00")])
    base = _linha(neve.neve_acumulada(h, p), "2022-01-05")
    # estraga tudo que vem depois do rótulo de D-1 10h (04/01), ou seja, depois das 09h LOCAL no inverno
    h2 = h.copy()
    depois = h2.datetime > pd.Timestamp("2022-01-04 09:00")
    h2.loc[depois, "snowfall"] = 999.0
    h2.loc[depois, "temperature"] = 30.0
    estragado = _linha(neve.neve_acumulada(h2, p), "2022-01-05")
    assert estragado["neve_obs_cm"] == base["neve_obs_cm"]
    # a rodada antiga (origem em D-3, 0,5 m/h) não entra: só 0,0001 m × 1000 × 24 h
    assert abs(base["neve_prev_cm"] - 2.4) < 1e-9


def test_no_inverno_a_hora_local_das_10h_de_d1_ainda_nao_estava_disponivel():
    # rótulo 11h de D-1 = 10h local no inverno: chega no bloco de D+1, então não pode entrar na neve de D
    h = _hist("2022-01-01", 24 * 6, -5.0, 0.0)
    h.loc[h.datetime == "2022-01-04 10:00", "snowfall"] = 50.0
    t = neve.neve_acumulada(h, _prev("2022-01-05", 0.0))
    assert _linha(t, "2022-01-05")["neve_obs_cm"] == 0.0
    h.loc[h.datetime == "2022-01-04 09:00", "snowfall"] = 50.0  # rótulo 10h: último disponível
    t = neve.neve_acumulada(h, _prev("2022-01-05", 0.0))
    assert _linha(t, "2022-01-05")["neve_obs_cm"] == 50.0


def test_no_verao_a_hora_local_das_10h_de_d1_entra():
    h = _hist("2022-06-01", 24 * 6, 10.0, 0.0)  # sem frio: com degelo em D-1 não acumula; usa D-7 sem degelo
    h["temperature"] = -1.0
    h.loc[h.datetime == "2022-06-04 10:00", "snowfall"] = 50.0
    t = neve.neve_acumulada(h, _prev("2022-06-05", 0.0))
    assert _linha(t, "2022-06-05")["neve_obs_cm"] == 50.0


def test_hora_repetida_do_outono_soma_as_duas_ocorrencias():
    h = _hist("2022-10-28", 24 * 4, -5.0, 0.0)
    extra = h[h.datetime == "2022-10-30 03:00"].assign(snowfall=2.0)
    h.loc[h.datetime == "2022-10-30 03:00", "snowfall"] = 1.0
    h = pd.concat([h, extra], ignore_index=True)
    t = neve.neve_acumulada(h, _prev("2022-10-31", 0.0))
    assert abs(_linha(t, "2022-10-31")["neve_obs_cm"] - 3.0) < 1e-9
    assert not t.duplicated(["county", "dia"]).any()


def test_horas_previsao_conta_as_horas_que_existem_nos_dias_de_troca():
    h = _hist("2022-03-25", 24 * 4, -5.0, 0.0)
    prev = _prev("2022-03-27", 0.001)
    prev = prev[prev.forecast_datetime.dt.hour != 3]  # primavera: sem 03:00
    t = neve.neve_acumulada(h, prev)
    r = _linha(t, "2022-03-27")
    assert r["horas_previsao"] == 23 and abs(r["neve_prev_cm"] - 23.0) < 1e-9
