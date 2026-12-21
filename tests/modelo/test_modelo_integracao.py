"""Testes sobre os dados reais tratados (`data/processado/`) e sobre os resultados versionados.

Os que dependem de `data/processado/` são pulados sem ele (os dados nunca entram no Git).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from dados.disponibilidade import disponivel_para
from modelo import atributos, leitura
from modelo.modelo import grade_do_dia

RAIZ = Path(__file__).resolve().parents[2]
PROCESSADO = RAIZ / "data" / "processado"
METRICAS = RAIZ / "resultados" / "modelo_metricas.json"

precisa_dados = pytest.mark.skipif(not (PROCESSADO / "alvo.parquet").exists(), reason="sem data/processado")


@pytest.fixture(scope="module")
def reais():
    b = leitura.carregar(PROCESSADO)
    return {k: v for k, v in b.items() if k != "precos"}


@precisa_dados
@pytest.mark.parametrize("dia", ["2022-06-10", "2022-10-30", "2022-12-24", "2023-01-15", "2023-03-26"])
def test_atributos_reais_nao_mudam_quando_o_futuro_muda(reais, dia):
    """Dias de verão, inverno, véspera de feriado e as duas trocas de horário (outubro e março)."""
    D = pd.Timestamp(dia)
    disp = disponivel_para(D, reais)
    grade = grade_do_dia(disp, D)
    completo = atributos.montar_atributos(reais, grade)
    so_disponivel = atributos.montar_atributos(disp, grade)
    pd.testing.assert_frame_equal(completo, so_disponivel)
    envenenado = {k: v.copy() for k, v in reais.items()}
    envenenado["alvo"].loc[envenenado["alvo"]["datetime"] >= D - pd.Timedelta(days=1), "target"] = 1e9
    pd.testing.assert_frame_equal(completo, atributos.montar_atributos(envenenado, grade))


@precisa_dados
def test_a_grade_e_a_foto_de_d_menos_2_e_so_deixa_de_fora_segmentos_novos(reais):
    """A grade usa só a foto de D-2: toda linha do alvo de D fica coberta, menos as de segmentos que não estão na foto."""
    cli = reais["cliente"]
    for dia in ["2021-12-15", "2022-06-10", "2022-10-30", "2023-05-31"]:
        D = pd.Timestamp(dia)
        chave = atributos.CHAVE + ["datetime"]
        grade = grade_do_dia(disponivel_para(D, reais), D)
        foto = cli[cli["date"] == D - pd.Timedelta(days=2)][atributos.SEGMENTO].drop_duplicates()
        assert set(map(tuple, grade[atributos.SEGMENTO].drop_duplicates().to_numpy())) == set(map(tuple, foto.to_numpy()))
        real = reais["alvo"][reais["alvo"]["datetime"].dt.normalize() == D]
        sem_par = real.merge(grade[chave], on=chave, how="left", indicator=True).query("_merge == 'left_only'")
        assert sem_par.merge(foto, on=atributos.SEGMENTO, how="inner").empty, f"{dia}: segmento da foto sem previsão"


@precisa_dados
def test_prever_dia_real_sem_alvo_passa_no_formato(reais):
    from modelo import modelo as mod
    from validacao.formato import validar_formato

    D = pd.Timestamp("2022-04-01")
    m = mod.treinar_de_bases(reais, D - pd.Timedelta(days=2), parametros={"num_threads": 4}, n_arvores=5)
    com = mod.prever(D, m, {**reais, "precos": leitura.carregar(PROCESSADO)["precos"]})
    sem = mod.prever(D, m, {**reais, "alvo": reais["alvo"][reais["alvo"]["datetime"].dt.normalize() < D],
                            "precos": leitura.carregar(PROCESSADO)["precos"]})
    validar_formato(sem)
    assert sem["real_kwh"].isna().all() and len(sem) == sem["previsto_kwh"].notna().sum()
    assert len(sem) >= len(com)  # a grade da foto prevê também segmentos sem alvo no dia


@precisa_dados
def test_a_leitura_de_src_dados_reproduz_a_linha_de_base_do_pr03():
    from validacao.executar import rodar
    from validacao.janelas import janelas_padrao
    from validacao.leitura import ler_alvo_tratado, ler_precos_tratado

    r = rodar(ler_alvo_tratado(PROCESSADO), ler_precos_tratado(PROCESSADO), janelas_padrao())
    versionado = json.loads((RAIZ / "resultados" / "baseline_metricas.json").read_text(encoding="utf-8"))
    assert r["melhor_lag_horas"] == versionado["melhor_lag_horas"]
    assert r["n_alvo_nas_janelas"] == versionado["n_alvo_nas_janelas"]
    for lag, mae in r["mae_linhas_comuns"].items():
        assert mae == pytest.approx(versionado["mae_kwh_nas_linhas_comuns"][f"lag{lag}h"], rel=1e-12)


@pytest.mark.skipif(not METRICAS.exists(), reason="sem resultados/modelo_metricas.json")
def test_o_modelo_supera_a_linha_de_base_em_mae_nas_linhas_em_comum():
    r = json.loads(METRICAS.read_text(encoding="utf-8"))["contra_baseline"]
    assert r["modelo"]["geral"]["mae_kwh"] < r["baseline"]["geral"]["mae_kwh"]
    for tipo in ("0", "1"):
        assert r["modelo"]["por_is_consumption"][tipo]["mae_kwh"] < r["baseline"]["por_is_consumption"][tipo]["mae_kwh"]


@pytest.mark.skipif(not METRICAS.exists(), reason="sem resultados/modelo_metricas.json")
def test_o_erro_em_euros_do_modelo_esta_documentado_com_e_sem_o_pico():
    g = json.loads(METRICAS.read_text(encoding="utf-8"))["modelo_principal"]["geral"]
    assert g["erro_eur_total"] > 0 and g["erro_eur_total_sem_pico"] > 0 and g["erro_eur_total_sem_pico"] < g["erro_eur_total"]
    assert np.isfinite(g["erro_eur_medio"])
