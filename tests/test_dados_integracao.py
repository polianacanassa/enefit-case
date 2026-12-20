"""Conferências com os dados reais. Só rodam se `data/processado/` existir (gerado por `python -m dados.pipeline`)."""
import json
from pathlib import Path

import pandas as pd
import pytest

from dados import disponibilidade as disp
from dados import clima, leitura, neve, pipeline, tratamento

PASTA = Path(__file__).resolve().parents[1] / "data" / "processado"
pytestmark = pytest.mark.skipif(not (PASTA / "contagens.json").exists(), reason="rode python -m dados.pipeline")


@pytest.fixture(scope="module")
def contagens():
    return json.loads((PASTA / "contagens.json").read_text())


def test_a_saida_gravada_e_do_codigo_atual(contagens):
    """Os testes abaixo leem os Parquet gravados; se o código mudou depois da última execução, eles não valem nada."""
    if contagens.get("codigo", {}).get("sha256") != pipeline.hash_do_codigo():
        pytest.fail("data/processado/ foi gerado por outra versão do código: rode "
                    "`PYTHONPATH=src python -m dados.pipeline` antes dos testes de integração")


def _ler(nome, **kw):
    return pd.read_parquet(PASTA / f"{nome}.parquet", **kw)


def test_528_alvos_nulos_descartados(contagens):
    assert contagens["alvo"]["alvos_nulos_descartados"] == 528
    assert contagens["alvo"]["nulos_por_dia"] == {"2021-10-31": 126, "2022-03-27": 134, "2022-10-30": 136, "2023-03-26": 132}
    assert _ler("alvo", columns=["target"])["target"].notna().all()


def test_linhas_das_trocas_de_horario_no_historico(contagens):
    h = contagens["historico"]
    # hora repetida do outono: 2 linhas × 112 estações × 2 outonos, mantidas e sinalizadas (H01: ~448)
    assert h["linhas_hora_repetida_outono_mantidas"] == 448
    assert h["linhas_duplicadas_no_csv_bruto_descartadas"] == 4  # a única exceção, sem relação com a troca de horário
    assert h["linhas_deslocadas_pela_conversao"] == 790274  # 46,2% das linhas (H12 registra o mesmo valor)
    assert h["linhas_saida"] == h["linhas_entrada"] - 4
    assert h["horas_locais_ausentes"] == ["2022-03-27 03:00:00", "2023-03-26 03:00:00"]  # 2 × 112 = 224 linhas vazias
    assert contagens["previsao"]["linhas_hora_repetida_mantidas"] == 896
    assert contagens["previsao"]["linhas_saida"] == contagens["previsao"]["linhas_entrada"]


def test_chaves_unicas_nas_tabelas_tratadas():
    assert not _ler("alvo", columns=["prediction_unit_id", "is_consumption", "datetime"]).duplicated().any()
    assert not _ler("historico", columns=["datetime", "latitude", "longitude", "ocorrencia"]).duplicated().any()
    assert not _ler("previsao", columns=["latitude", "longitude", "origin_datetime", "hours_ahead"]).duplicated().any()
    assert not _ler("precos", columns=["forecast_date"]).duplicated().any()
    assert not _ler("neve", columns=["county", "dia"]).duplicated().any()
    assert not _ler("historico_condado", columns=["county", "datetime", "ocorrencia"]).duplicated().any()
    assert not _ler("previsao_condado", columns=["county", "origin_datetime", "hours_ahead"]).duplicated().any()


def test_juncao_estacao_condado_nao_muda_linhas(contagens):
    assert contagens["previsao"]["linhas_saida"] == len(_ler("previsao", columns=["la"]))
    assert contagens["historico"]["linhas_saida"] == len(_ler("historico", columns=["la"]))
    assert contagens["estacoes"]["condados_sem_estacao"] == [12]


def test_previsao_sem_valores_negativos_nas_colunas_truncadas(contagens):
    p = _ler("previsao", columns=tratamento.COLUNAS_TRUNCADAS_EM_ZERO)
    assert (p.min() >= 0).all()
    assert contagens["previsao"]["negativos_truncados_em_zero"] == {
        "direct_solar_radiation": 61559, "surface_solar_radiation_downwards": 41682,
        "snowfall": 36466, "total_precipitation": 79808}
    assert (_ler("previsao_condado", columns=["snowfall", "total_precipitation"]).min() >= 0).all()
    assert (_ler("neve", columns=["neve_acumulada_cm"])["neve_acumulada_cm"] >= 0).all()


def test_truncar_a_neve_prevista_nao_muda_com_neve_e_o_desvio_e_minimo():
    """Evidência da decisão 15, reproduzível: neve com e sem a truncagem do snowfall previsto, a partir do CSV bruto."""
    bruto = Path(__file__).resolve().parents[1] / "data" / "extraido"
    if not (bruto / "forecast_weather.csv").exists():
        pytest.skip("data/extraido/ ausente: baixe os dados (scripts/baixar_dados.sh)")
    mapa = clima.mapa_estacao_condado(leitura.ler("estacoes", bruto))
    cols = ["latitude", "longitude", "origin_datetime", "hours_ahead", "forecast_datetime", "snowfall"]
    prev = pd.read_csv(bruto / "forecast_weather.csv", usecols=cols, parse_dates=["origin_datetime", "forecast_datetime"])
    prev = clima.anexar_condado(prev, mapa)
    hist = _ler("historico_condado", columns=["county", "datetime", "temperature", "snowfall"])
    chave, hora = ["origin_datetime", "hours_ahead", "forecast_datetime"], ["origin_datetime", "forecast_datetime"]

    def neve_de(p):
        return neve.neve_acumulada(hist, clima.clima_por_condado(p, chave, ["snowfall"], hora))

    sem = neve_de(prev)  # sem truncar
    com = neve_de(prev.assign(snowfall=prev["snowfall"].clip(lower=0)))
    m = sem.merge(com, on=["county", "dia"], suffixes=("_sem", "_com"), validate="1:1")
    assert (m["neve_acumulada_cm_sem"] < 0).sum() == 180  # o achado do QA
    assert (m["neve_acumulada_cm_com"] >= 0).all()
    assert (m["com_neve_sem"] == m["com_neve_com"]).all()  # nenhum com_neve muda
    desvio = (m["neve_acumulada_cm_com"] - m["neve_acumulada_cm_sem"]).abs()
    assert desvio.max() < 0.003  # cm; medido: 0,0023
    assert (desvio > 1e-12).sum() == 2815  # condado-dias cujo valor contínuo muda


def test_hora_repetida_nas_tabelas_por_condado_permite_juntar_sem_duplicar():
    h = _ler("historico_condado", columns=["county", "datetime", "ocorrencia", "hora_repetida"])
    assert int((h["ocorrencia"] == 2).sum()) == 32 and h["hora_repetida"].sum() == 64  # 16 condados × 2 outonos
    assert not h[~h["hora_repetida"]].duplicated(["county", "datetime"]).any()
    p = _ler("previsao_condado", columns=["county", "origin_datetime", "forecast_datetime", "hora_repetida"])
    assert not p[~p["hora_repetida"]].duplicated(["county", "origin_datetime", "forecast_datetime"]).any()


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


def _bloco_do_rotulo(rotulo):
    """data_block_id de um rótulo do histórico: o bloco 1 vai até 01/09/2021 10h e cada bloco seguinte cobre 24 h."""
    base = pd.Timestamp("2021-09-01 11:00")
    return ((rotulo - base) // pd.Timedelta(hours=24) + 2).where(rotulo >= base, 1)


def test_o_bloco_do_historico_segue_o_rotulo_de_11h_a_10h():
    h = _ler("historico", columns=["datetime_rotulo", "data_block_id"])
    assert (_bloco_do_rotulo(h["datetime_rotulo"]) == h["data_block_id"]).all()


@pytest.mark.parametrize("dia", ["2021-09-03", "2022-01-15", "2022-03-28", "2022-06-10", "2022-10-31", "2022-11-15", "2023-05-31"])
def test_historico_disponivel_e_exatamente_o_dos_blocos_ate_o_de_d(dia):
    """Contra o data_block_id real (não contra a definição da própria função): no inverno a hora local de D-1 10h ainda não chegou."""
    D = pd.Timestamp(dia)
    h = _ler("historico", columns=["datetime", "datetime_rotulo", "data_block_id", "latitude", "longitude"])
    bloco_de_d = (D - pd.Timestamp("2021-09-01")).days  # bloco que traz o rótulo de D-2 11h a D-1 10h
    s = disp.disponivel_para(D, {"historico": h})["historico"]
    assert s["data_block_id"].max() <= bloco_de_d
    assert len(s) == int((h["data_block_id"] <= bloco_de_d).sum())
