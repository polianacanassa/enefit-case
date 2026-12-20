"""Conferências com os dados reais. Só rodam se `data/processado/` existir (gerado por `python -m dados.pipeline`)."""
import json
from pathlib import Path

import pandas as pd
import pytest

from dados import disponibilidade as disp

PASTA = Path(__file__).resolve().parents[1] / "data" / "processado"
pytestmark = pytest.mark.skipif(not (PASTA / "contagens.json").exists(), reason="rode python -m dados.pipeline")


@pytest.fixture(scope="module")
def contagens():
    return json.loads((PASTA / "contagens.json").read_text())


def _ler(nome, **kw):
    return pd.read_parquet(PASTA / f"{nome}.parquet", **kw)


def test_528_alvos_nulos_descartados(contagens):
    assert contagens["alvo"]["alvos_nulos_descartados"] == 528
    assert contagens["alvo"]["nulos_por_dia"] == {"2021-10-31": 126, "2022-03-27": 134, "2022-10-30": 136, "2023-03-26": 132}
    assert _ler("alvo", columns=["target"])["target"].notna().all()


def test_linhas_das_trocas_de_horario_no_historico(contagens):
    h = contagens["historico"]
    assert h["linhas_hora_repetida_outono_descartadas"] == 448  # 2 linhas × 112 estações × 2 outonos (H01: ~448)
    assert h["linhas_duplicadas_no_csv_bruto_descartadas"] == 4
    assert h["linhas_deslocadas_pela_conversao"] == 790274  # 46,2% das linhas (H12 registra o mesmo valor)
    assert h["linhas_saida"] == h["linhas_entrada"] - 452


def test_chaves_unicas_nas_tabelas_tratadas():
    assert not _ler("alvo", columns=["prediction_unit_id", "is_consumption", "datetime"]).duplicated().any()
    assert not _ler("historico", columns=["datetime", "latitude", "longitude"]).duplicated().any()
    assert not _ler("previsao", columns=["latitude", "longitude", "origin_datetime", "forecast_datetime"]).duplicated().any()
    assert not _ler("precos", columns=["forecast_date"]).duplicated().any()
    assert not _ler("neve", columns=["county", "dia"]).duplicated().any()
    assert not _ler("historico_condado", columns=["county", "datetime"]).duplicated().any()
    assert not _ler("previsao_condado", columns=["county", "origin_datetime", "forecast_datetime"]).duplicated().any()


def test_juncao_estacao_condado_nao_muda_linhas(contagens):
    assert contagens["previsao"]["linhas_saida"] == len(_ler("previsao", columns=["la"]))
    assert contagens["historico"]["linhas_saida"] == len(_ler("historico", columns=["la"]))
    assert contagens["estacoes"]["condados_sem_estacao"] == [12]


def test_previsao_sem_radiacao_negativa():
    p = _ler("previsao", columns=["direct_solar_radiation", "surface_solar_radiation_downwards"])
    assert (p.min() >= 0).all()


def test_condado_12_recebe_media_nacional_e_so_ele():
    h = _ler("historico_condado", columns=["county", "media_nacional"])
    assert set(h.loc[h.media_nacional, "county"]) == {12}
    assert sorted(h["county"].unique()) == list(range(16))


@pytest.mark.parametrize("dia", ["2021-10-31", "2022-03-27", "2022-06-10", "2023-03-26", "2023-05-31"])
def test_disponivel_para_com_dados_reais(dia):
    D = pd.Timestamp(dia)
    bases = {"alvo": _ler("alvo"), "precos": _ler("precos"), "gas": _ler("gas"),
             "historico": _ler("historico_condado"), "previsao": _ler("previsao_condado"), "neve": _ler("neve")}
    s = disp.disponivel_para(D, bases)
    assert s["alvo"]["datetime"].max() < D - pd.Timedelta(days=1)
    assert s["historico"]["datetime"].max() <= disp.ultima_hora_historico(D)
    assert s["precos"]["forecast_date"].max() < D and s["gas"]["forecast_date"].max() < D
    assert s["previsao"]["origin_datetime"].max() <= disp.corte(D)
    assert (s["previsao"]["forecast_datetime"].dt.normalize() == D).all()
    assert s["neve"]["dia"].max() == D
    assert 22 <= s["previsao"].groupby("county").size().min() <= 25
