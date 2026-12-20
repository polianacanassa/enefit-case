"""Testes do tratamento das bases (src/dados/tratamento.py e clima.py) com dados sintéticos."""
import numpy as np
import pandas as pd
import pytest

from dados import clima, tratamento


def _alvo(horas, nulos_em=()):
    ts = pd.to_datetime(list(horas))
    df = pd.DataFrame({"prediction_unit_id": 0, "is_consumption": 0, "datetime": ts, "target": 1.0})
    df.loc[df["datetime"].isin(pd.to_datetime(list(nulos_em))), "target"] = np.nan
    return df


def test_alvo_descarta_so_os_nulos_das_3h():
    horas = pd.date_range("2022-03-27 00:00", periods=24, freq="h")
    df = _alvo(horas, nulos_em=["2022-03-27 03:00"])
    saida, c = tratamento.tratar_alvo(df)
    assert len(saida) == 23 and saida["target"].notna().all()
    assert c["alvos_nulos_descartados"] == 1 and c["nulos_por_dia"] == {"2022-03-27": 1}


def test_alvo_nulo_fora_das_3h_levanta_erro():
    horas = pd.date_range("2022-03-27 00:00", periods=24, freq="h")
    with pytest.raises(ValueError, match="fora das 03:00"):
        tratamento.tratar_alvo(_alvo(horas, nulos_em=["2022-03-27 10:00"]))


def test_alvo_nulo_as_3h_de_um_dia_comum_levanta_erro():
    horas = pd.date_range("2022-06-10 00:00", periods=24, freq="h")
    with pytest.raises(ValueError, match="dia de troca"):
        tratamento.tratar_alvo(_alvo(horas, nulos_em=["2022-06-10 03:00"]))


@pytest.mark.parametrize("dia", ["2021-10-31", "2022-03-27", "2022-10-30", "2023-03-26"])
def test_dias_de_troca_sao_o_ultimo_domingo_de_marco_e_outubro(dia):
    assert tratamento._e_dia_de_troca(pd.Timestamp(dia))


@pytest.mark.parametrize("dia", ["2022-03-20", "2022-10-23", "2022-06-26", "2022-03-28"])
def test_outros_dias_nao_sao_troca(dia):
    assert not tratamento._e_dia_de_troca(pd.Timestamp(dia))


def test_alvo_chave_duplicada_levanta_erro():
    df = _alvo(["2022-01-01 00:00", "2022-01-01 00:00"])
    with pytest.raises(ValueError, match="duplicada"):
        tratamento.tratar_alvo(df)


def _estacoes():
    return pd.DataFrame({"county_name": ["A", "B", None], "longitude": [24.7, 25.0, 26.0],
                         "latitude": [58.49999, 59.0, 60.0], "county": [0.0, 1.0, np.nan]})


def test_mapa_arredonda_coordenadas_e_ignora_estacao_sem_condado():
    mapa = clima.mapa_estacao_condado(_estacoes())
    assert len(mapa) == 2
    assert mapa.loc[(mapa.la == 58.5) & (mapa.lo == 24.7), "county"].item() == 0


def _hist(rotulos, lat=58.5, lon=24.7):
    ts = pd.to_datetime(list(rotulos))
    return pd.DataFrame({"datetime": ts, "temperature": 1.0, "latitude": lat, "longitude": lon, "data_block_id": 1.0})


def test_historico_inverno_desloca_menos_1h_e_verao_nao():
    h = _hist(["2022-01-10 12:00", "2022-07-10 12:00"])
    saida, c = tratamento.tratar_historico(h, clima.mapa_estacao_condado(_estacoes()))
    assert list(saida["datetime"]) == [pd.Timestamp("2022-01-10 11:00"), pd.Timestamp("2022-07-10 12:00")]
    assert list(saida["datetime_rotulo"]) == [pd.Timestamp("2022-01-10 12:00"), pd.Timestamp("2022-07-10 12:00")]
    assert c["linhas_deslocadas_pela_conversao"] == 1


def test_historico_hora_repetida_do_outono_e_mantida_e_sinalizada():
    # 2022-10-30: rótulos 03:00 e 04:00 (UTC+3) são instantes distintos e viram a mesma 03:00 local (EEST e EET).
    h = _hist(["2022-10-30 02:00", "2022-10-30 03:00", "2022-10-30 04:00", "2022-10-30 05:00"])
    saida, c = tratamento.tratar_historico(h, clima.mapa_estacao_condado(_estacoes()))
    assert len(saida) == 4 and c["linhas_hora_repetida_outono_mantidas"] == 2
    assert list(saida["datetime"].dt.strftime("%H")) == ["02", "03", "03", "04"]
    assert list(saida["ocorrencia"]) == [1, 1, 2, 1]
    assert list(saida["hora_repetida"]) == [False, True, True, False]
    assert not saida.duplicated(["datetime", "latitude", "longitude", "ocorrencia"]).any()
    # a ocorrência 1 é a primeira vez que o relógio marca 03:00 (rótulo 03:00)
    assert saida.loc[saida.ocorrencia == 2, "datetime_rotulo"].item() == pd.Timestamp("2022-10-30 04:00")


def test_historico_primavera_nao_tem_03h_local():
    h = _hist(pd.date_range("2022-03-27 00:00", periods=8, freq="h"))
    saida, c = tratamento.tratar_historico(h, clima.mapa_estacao_condado(_estacoes()))
    assert pd.Timestamp("2022-03-27 03:00") not in set(saida["datetime"])
    assert c["horas_locais_ausentes"] == ["2022-03-27 03:00:00"]
    assert len(saida) == 8  # a lacuna não descarta linhas


def test_historico_duplicata_do_csv_bruto_e_descartada_e_contada_a_parte():
    h = pd.concat([_hist(["2022-11-12 15:00"] * 2), _hist(["2022-11-12 16:00"])], ignore_index=True)
    saida, c = tratamento.tratar_historico(h, clima.mapa_estacao_condado(_estacoes()))
    assert c["linhas_duplicadas_no_csv_bruto_descartadas"] == 2
    assert c["linhas_hora_repetida_outono_mantidas"] == 0
    assert len(saida) == 1


def _prev(origem, horas, lat=58.5, lon=24.7, rad=1.0):
    n = len(horas)
    return pd.DataFrame({
        "latitude": lat, "longitude": lon, "origin_datetime": pd.Timestamp(origem), "hours_ahead": range(1, n + 1),
        "forecast_datetime": pd.to_datetime(list(horas)), "temperature": 0.0,
        "direct_solar_radiation": rad, "surface_solar_radiation_downwards": rad, "snowfall": 0.0,
        "total_precipitation": 0.0})


def test_previsao_trunca_radiacao_negativa_em_zero_e_mantem_nulo():
    p = _prev("2022-01-09 02:00", pd.date_range("2022-01-10", periods=3, freq="h"), rad=-0.5)
    p.loc[2, "surface_solar_radiation_downwards"] = np.nan
    saida, c = tratamento.tratar_previsao(p, clima.mapa_estacao_condado(_estacoes()))
    assert (saida["direct_solar_radiation"] == 0).all()
    assert saida["surface_solar_radiation_downwards"].isna().sum() == 1
    assert c["negativos_truncados_em_zero"] == {"direct_solar_radiation": 3, "surface_solar_radiation_downwards": 2,
                                               "snowfall": 0, "total_precipitation": 0}


def test_previsao_trunca_neve_e_precipitacao_negativas_em_zero_e_nao_mexe_nos_positivos():
    p = _prev("2022-01-09 02:00", pd.date_range("2022-01-10", periods=4, freq="h"))
    p["snowfall"] = [-3.8e-6, 0.0, 0.002, -1e-9]
    p["total_precipitation"] = [-1.5e-5, 0.001, -2e-6, 0.0]
    saida, c = tratamento.tratar_previsao(p, clima.mapa_estacao_condado(_estacoes()))
    assert list(saida["snowfall"]) == [0.0, 0.0, 0.002, 0.0]
    assert list(saida["total_precipitation"]) == [0.0, 0.001, 0.0, 0.0]
    assert c["negativos_truncados_em_zero"]["snowfall"] == 2 and c["negativos_truncados_em_zero"]["total_precipitation"] == 2


def test_media_por_condado_da_neve_prevista_so_fica_correta_se_a_truncagem_vem_antes_da_media():
    # duas estações do mesmo condado com -1 e 3: truncando ANTES a média é (0 + 3) / 2 = 1,5; truncando depois seria 1,0
    est = pd.DataFrame({"county_name": ["A", "A"], "longitude": [24.7, 24.8], "latitude": [58.5, 58.5], "county": [0.0, 0.0]})
    a = _prev("2022-01-09 02:00", pd.date_range("2022-01-10", periods=2, freq="h"), lat=58.5, lon=24.7)
    b = _prev("2022-01-09 02:00", pd.date_range("2022-01-10", periods=2, freq="h"), lat=58.5, lon=24.8)
    a["snowfall"], b["snowfall"] = -1.0, 3.0
    saida, _ = tratamento.tratar_previsao(pd.concat([a, b], ignore_index=True), clima.mapa_estacao_condado(est))
    c = clima.clima_por_condado(saida, ["origin_datetime", "hours_ahead", "forecast_datetime"], ["snowfall"],
                                ["origin_datetime", "forecast_datetime"])
    assert (c.loc[c.county == 0, "snowfall"] == 1.5).all()
    assert (c["snowfall"] >= 0).all()


def test_previsao_hora_repetida_do_outono_e_mantida_e_sinalizada():
    horas = ["2022-10-31 02:00", "2022-10-31 03:00", "2022-10-31 03:00", "2022-10-31 04:00"]
    p = _prev("2022-10-30 02:00", horas)
    saida, c = tratamento.tratar_previsao(p, clima.mapa_estacao_condado(_estacoes()))
    assert len(saida) == 4 and c["linhas_hora_repetida_mantidas"] == 2 and c["chaves_repetidas"] == 1
    assert list(saida["ocorrencia"]) == [1, 1, 2, 1]  # a de menor `hours_ahead` é a ocorrência 1
    assert not saida.duplicated(["latitude", "longitude", "origin_datetime", "hours_ahead"]).any()


def test_previsao_chave_com_hours_ahead_repetido_levanta_erro():
    p = _prev("2022-01-09 02:00", pd.date_range("2022-01-10", periods=2, freq="h"))
    p["hours_ahead"] = 1
    with pytest.raises(ValueError, match="duplicada"):
        tratamento.tratar_previsao(p, clima.mapa_estacao_condado(_estacoes()))


def test_juntar_falha_quando_a_chave_da_direita_repete():
    esq = pd.DataFrame({"k": [1, 2]})
    dir_ = pd.DataFrame({"k": [1, 1], "v": [10, 11]})
    with pytest.raises(Exception):
        clima.juntar(esq, dir_, ["k"])


def test_anexar_condado_nao_muda_o_numero_de_linhas():
    h = pd.concat([_hist(["2022-01-10 12:00"], lat=58.49999), _hist(["2022-01-10 12:00"], lat=61.0)])
    saida = clima.anexar_condado(h, clima.mapa_estacao_condado(_estacoes()))
    assert len(saida) == len(h)
    assert saida["county"].isna().sum() == 1  # estação fora do mapeamento


def test_condado_sem_estacao_recebe_media_nacional():
    h = pd.concat([_hist(["2022-01-10 12:00"], lat=58.5, lon=24.7).assign(temperature=10.0),
                   _hist(["2022-01-10 12:00"], lat=61.0, lon=26.0).assign(temperature=20.0)])
    h = clima.anexar_condado(h, clima.mapa_estacao_condado(_estacoes()))
    c = clima.clima_por_condado(h, ["datetime"], ["temperature"], ["datetime"])
    assert sorted(c["county"].unique()) == list(range(16))
    assert len(c) == 16 and not c.duplicated(["county", "datetime"]).any()
    assert c.loc[c.county == 0, "temperature"].item() == 10.0  # só a estação mapeada
    c12 = c[c.county == 12].iloc[0]
    assert c12["temperature"] == 15.0 and bool(c12["media_nacional"])  # média das 2 estações


def test_clima_por_condado_sinaliza_a_hora_repetida():
    h = _hist(["2022-10-30 02:00", "2022-10-30 03:00", "2022-10-30 04:00", "2022-10-30 05:00"])
    h, _ = tratamento.tratar_historico(h, clima.mapa_estacao_condado(_estacoes()))
    c = clima.clima_por_condado(h, ["datetime", "ocorrencia"], ["temperature"], ["datetime"])
    c0 = c[c.county == 0]
    assert list(c0["hora_repetida"]) == [False, True, True, False]
    assert not c.duplicated(["county", "datetime", "ocorrencia"]).any()
    # para juntar por hora local sem duplicar: só hora_repetida = False
    assert not c[~c.hora_repetida].duplicated(["county", "datetime"]).any()
