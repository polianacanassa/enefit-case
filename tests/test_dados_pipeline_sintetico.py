"""Pipeline completo com CSVs sintéticos pequenos: roda em qualquer clone, sem data/ (CI).

Cobre o outono de 2022 (troca de horário em 30/10) e confere os critérios de aceite em miniatura: alvos nulos
descartados, hora repetida mantida e sinalizada, chaves únicas, junção estação → condado sem duplicar linhas,
condado 12 com média nacional e a função de disponibilidade sobre a saída gravada.
"""
import json

import numpy as np
import pandas as pd
import pytest

from dados import disponibilidade as disp
from dados import pipeline

ESTACOES = [(58.5, 24.7, 0), (59.0, 25.0, 1), (60.0, 26.0, None)]  # a última não tem condado
DIAS = pd.date_range("2022-10-28", "2022-11-01", freq="D")


def _escrever(pasta):
    pd.DataFrame({"county_name": ["A", "B", None], "longitude": [e[1] for e in ESTACOES],
                  "latitude": [58.49999, 59.0, 60.0], "county": [0, 1, np.nan]}
                 ).to_csv(pasta / "weather_station_to_county_mapping.csv", index=False)

    # alvo: 2 unidades, todas as horas de 28/10 a 31/10; 03:00 de 30/10 nulo (troca de horário)
    horas = pd.date_range("2022-10-28", "2022-10-31 23:00", freq="h")
    linhas = []
    for u, cons in ((0, 0), (0, 1)):
        d = pd.DataFrame({"county": 0, "is_business": 0, "product_type": 1, "target": 1.0, "is_consumption": cons,
                          "datetime": horas, "prediction_unit_id": u})
        linhas.append(d)
    alvo = pd.concat(linhas, ignore_index=True)
    alvo["data_block_id"] = (alvo["datetime"].dt.normalize() - pd.Timestamp("2022-10-28")).dt.days
    alvo["row_id"] = range(len(alvo))
    alvo.loc[alvo["datetime"] == "2022-10-30 03:00", "target"] = np.nan
    alvo.to_csv(pasta / "train.csv", index=False)

    pd.DataFrame({"product_type": 1, "county": 0, "eic_count": 5, "installed_capacity": 10.0, "is_business": 0,
                  "date": DIAS, "data_block_id": range(len(DIAS))}).to_csv(pasta / "client.csv", index=False)
    pd.DataFrame({"forecast_date": DIAS, "lowest_price_per_mwh": 1.0, "highest_price_per_mwh": 2.0,
                  "origin_date": DIAS - pd.Timedelta(days=1), "data_block_id": range(len(DIAS))}
                 ).to_csv(pasta / "gas_prices.csv", index=False)
    ph = pd.date_range("2022-10-28", "2022-11-01 23:00", freq="h")  # hora CET: sem lacuna no outono
    pd.DataFrame({"forecast_date": ph, "euros_per_mwh": 50.0, "origin_date": ph - pd.Timedelta(days=1),
                  "data_block_id": range(len(ph))}).to_csv(pasta / "electricity_prices.csv", index=False)

    # histórico: rótulos UTC+3 de 28/10 00:00 a 01/11 10:00 (contínuos, sem lacuna nem repetição)
    rot = pd.date_range("2022-10-28", "2022-11-01 10:00", freq="h")
    hist = pd.concat([pd.DataFrame({"datetime": rot, "latitude": la, "longitude": lo}) for la, lo, _ in ESTACOES])
    for c in ("temperature", "dewpoint", "rain", "snowfall", "surface_pressure", "cloudcover_total", "cloudcover_low",
              "cloudcover_mid", "cloudcover_high", "windspeed_10m", "winddirection_10m", "shortwave_radiation",
              "direct_solar_radiation", "diffuse_radiation"):
        hist[c] = 1.0
    hist["data_block_id"] = 1.0
    hist.to_csv(pasta / "historical_weather.csv", index=False)

    # previsão: uma rodada por dia às 02h (relógio local, com a hora repetida de 30/10), 48 h cada
    linhas = []
    for o in pd.date_range("2022-10-28 02:00", "2022-10-31 02:00", freq="D"):
        inst = pd.date_range(o.tz_localize("Europe/Tallinn").tz_convert("UTC") + pd.Timedelta(hours=1), periods=48, freq="h")
        loc = inst.tz_convert("Europe/Tallinn").tz_localize(None)
        for la, lo, _ in ESTACOES:
            linhas.append(pd.DataFrame({"latitude": la, "longitude": lo, "origin_datetime": o, "hours_ahead": range(1, 49),
                                        "forecast_datetime": loc, "temperature": 1.0, "dewpoint": 1.0,
                                        "cloudcover_high": 0.0, "cloudcover_low": 0.0, "cloudcover_mid": 0.0,
                                        "cloudcover_total": 0.0, "10_metre_u_wind_component": 0.0,
                                        "10_metre_v_wind_component": 0.0, "data_block_id": 1,
                                        "direct_solar_radiation": -0.5, "surface_solar_radiation_downwards": 1.0,
                                        "snowfall": 0.0, "total_precipitation": 0.0}))
    pd.concat(linhas, ignore_index=True).to_csv(pasta / "forecast_weather.csv", index=False)


@pytest.fixture(scope="module")
def saida(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("sintetico")
    entrada, destino = raiz / "extraido", raiz / "processado"
    entrada.mkdir()
    _escrever(entrada)
    contagens = pipeline.processar(entrada, destino)
    return destino, contagens


def _ler(destino, nome):
    return pd.read_parquet(destino / f"{nome}.parquet")


def test_alvo_nulo_da_troca_de_horario_e_descartado(saida):
    destino, c = saida
    assert c["alvo"]["alvos_nulos_descartados"] == 2  # 2 linhas (consumo e produção) às 03:00 de 30/10
    assert _ler(destino, "alvo")["target"].notna().all()
    assert len(_ler(destino, "alvo")) == c["alvo"]["linhas_entrada"] - 2


def test_hora_repetida_do_outono_e_mantida_e_sinalizada(saida):
    destino, c = saida
    h = _ler(destino, "historico")
    assert c["historico"]["linhas_hora_repetida_outono_mantidas"] == 6  # 2 cópias × 3 estações
    assert len(h) == c["historico"]["linhas_entrada"]
    assert h["hora_repetida"].sum() == 6 and set(h.loc[h.hora_repetida, "ocorrencia"]) == {1, 2}
    p = _ler(destino, "previsao")
    assert c["previsao"]["linhas_hora_repetida_mantidas"] > 0 and len(p) == c["previsao"]["linhas_entrada"]
    assert (p["direct_solar_radiation"] >= 0).all()  # H13: truncada em zero
    assert c["previsao"]["negativos_truncados_em_zero"]["direct_solar_radiation"] == len(p)


def test_chaves_unicas_e_juncao_sem_duplicar_linhas(saida):
    destino, c = saida
    assert not _ler(destino, "historico").duplicated(["latitude", "longitude", "datetime", "ocorrencia"]).any()
    assert not _ler(destino, "previsao").duplicated(["latitude", "longitude", "origin_datetime", "hours_ahead"]).any()
    assert not _ler(destino, "historico_condado").duplicated(["county", "datetime", "ocorrencia"]).any()
    assert not _ler(destino, "previsao_condado").duplicated(["county", "origin_datetime", "hours_ahead"]).any()
    assert not _ler(destino, "neve").duplicated(["county", "dia"]).any()
    assert c["estacoes"]["condados_sem_estacao"] == list(range(2, 16))
    assert _ler(destino, "historico")["county"].isna().sum() == len(_ler(destino, "historico")) // 3  # estação sem condado


def test_tabelas_por_condado_sinalizam_a_hora_repetida(saida):
    destino, _ = saida
    h = _ler(destino, "historico_condado")
    assert h["hora_repetida"].sum() == 16 * 2 and not h[~h["hora_repetida"]].duplicated(["county", "datetime"]).any()
    p = _ler(destino, "previsao_condado")
    assert p["hora_repetida"].any()
    assert not p[~p["hora_repetida"]].duplicated(["county", "origin_datetime", "forecast_datetime"]).any()


def test_condados_sem_estacao_recebem_media_nacional(saida):
    destino, _ = saida
    h = _ler(destino, "historico_condado")
    assert sorted(h["county"].unique()) == list(range(16))
    assert set(h.loc[h.media_nacional, "county"]) == set(range(2, 16))


def test_horas_previsao_na_neve_nos_dias_de_troca(saida):
    destino, _ = saida
    n = _ler(destino, "neve")
    assert n.loc[n["dia"] == "2022-10-30", "horas_previsao"].eq(25).all()  # outono: 03:00 duas vezes
    assert n.loc[n["dia"] == "2022-10-31", "horas_previsao"].eq(24).all()


def test_disponibilidade_sobre_a_saida_gravada(saida):
    destino, _ = saida
    D = pd.Timestamp("2022-10-31")  # D-1 = 30/10 em horário padrão
    bases = {nome: _ler(destino, nome) for nome in ("alvo", "precos", "gas", "historico", "previsao")}
    s = disp.disponivel_para(D, bases)
    assert s["alvo"]["datetime"].max() == pd.Timestamp("2022-10-29 23:00")
    assert s["historico"]["datetime_rotulo"].max() == pd.Timestamp("2022-10-30 10:00")
    assert s["historico"]["datetime"].max() == pd.Timestamp("2022-10-30 09:00")  # rótulo 10h = 07h UTC = 09h EET
    assert (s["previsao"]["origin_datetime"] == pd.Timestamp("2022-10-30 02:00")).all()
    assert s["precos"]["forecast_date"].max() == pd.Timestamp("2022-10-30 23:00")


def test_contagens_gravadas_em_json(saida):
    destino, c = saida
    assert json.loads((destino / "contagens.json").read_text())["alvo"]["alvos_nulos_descartados"] == c["alvo"]["alvos_nulos_descartados"]
