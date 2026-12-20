"""QA funcional do PR-03: validação temporal e linha de base.

Parte sintética: DataFrames pequenos montados à mão, sem dados reais.
Parte real: usa data/extraido/ e é pulada (skip) quando os dados não existem.
O executor é chamado como o usuário o chamaria (`python -m validacao.executar --saida <tmp>`),
nunca grava em resultados/.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))

from validacao.baseline import prever_lag, verificar_relogio  # noqa: E402
from validacao.executar import rodar  # noqa: E402
from validacao.formato import COLUNAS_SAIDA, para_formato_saida, validar_formato  # noqa: E402
from validacao.janelas import (Janela, janelas_crescentes, janelas_padrao, meses_cobertos,  # noqa: E402
                               ultimo_alvo_disponivel)
from validacao.leitura import CHAVE, ler_alvo  # noqa: E402
from validacao.metricas import adicionar_erros, calcular_metricas  # noqa: E402

DADOS = RAIZ / "data" / "extraido"
precisa_dados = pytest.mark.skipif(
    not (DADOS / "train.csv").exists() or not (DADOS / "electricity_prices.csv").exists(),
    reason="data/extraido/ ausente")


# ---------------------------------------------------------------- auxiliares sintéticos

def serie(inicio, fim, county=0, biz=0, prod=1, cons=1, f=None):
    idx = pd.date_range(inicio, fim, freq="h")
    n = np.arange(len(idx), dtype=float)
    return pd.DataFrame({"county": county, "is_business": biz, "product_type": prod, "is_consumption": cons,
                         "datetime": idx, "target": f(n) if f else n + 1.0})


def alvo_de(*series):
    return pd.concat(series, ignore_index=True).sort_values(CHAVE + ["datetime"], ignore_index=True)


def precos_de(inicio, fim, valor=100.0):
    idx = pd.date_range(inicio, fim, freq="h")
    return pd.DataFrame({"datetime": idx, "preco_eur_mwh": valor})


def uma_janela(ini, fim):
    return [Janela("J1", pd.Timestamp(ini), pd.Timestamp(fim))]


# ---------------------------------------------------------------- critério 1: relógio D-2

@pytest.mark.parametrize("lag", [0, 1, 24, 47])
def test_lag_menor_que_48h_e_vazamento(lag):
    a = alvo_de(serie("2022-04-01", "2022-04-20"))
    with pytest.raises(ValueError, match="vazamento"):
        prever_lag(a, uma_janela("2022-04-10", "2022-04-12"), lag)


@pytest.mark.parametrize("lag", [48, 168])
def test_nenhuma_previsao_usa_alvo_posterior_a_d_menos_2(lag):
    a = alvo_de(serie("2022-04-01", "2022-05-20"))
    p = prever_lag(a, uma_janela("2022-04-10", "2022-05-20"), lag)
    assert len(p) > 0
    limite = p["datetime"].dt.normalize() - pd.Timedelta(days=2)
    assert (p["data_alvo_usada"] <= limite).all()
    # o valor previsto e exatamente o alvo da hora lag horas antes (alvo = indice+1)
    esperado = p["real_kwh"] - lag
    assert np.allclose(p["previsto_kwh"], esperado)


def test_verificar_relogio_pega_fonte_adulterada():
    a = alvo_de(serie("2022-04-01", "2022-04-20"))
    p = prever_lag(a, uma_janela("2022-04-10", "2022-04-12"), 48)
    verificar_relogio(p)
    p.loc[p.index[0], "data_alvo_usada"] = p.loc[p.index[0], "datetime"].normalize() - pd.Timedelta(days=1)
    with pytest.raises(ValueError, match="posterior a D-2"):
        verificar_relogio(p)


def test_ultimo_alvo_disponivel_e_d_menos_2():
    assert ultimo_alvo_disponivel(pd.Timestamp("2022-06-10 15:00")) == pd.Timestamp("2022-06-08")


def test_fim_treino_da_janela_e_d_menos_2_do_inicio():
    j = Janela("J", pd.Timestamp("2022-06-01"), pd.Timestamp("2022-07-31"))
    assert j.fim_treino() == pd.Timestamp("2022-05-30")


# ---------------------------------------------------------------- critério 2: janelas abr-set

def test_janelas_padrao_cobrem_abril_a_setembro_e_nao_se_sobrepoem():
    js = janelas_padrao()
    assert set(range(4, 10)) <= meses_cobertos(js)
    for a, b in zip(js, js[1:]):
        assert b.inicio == a.fim + pd.Timedelta(days=1)
    assert all(j.inicio <= j.fim for j in js)


def test_janelas_crescentes_historico_cresce():
    js = janelas_padrao()
    fins = [j.fim_treino() for j in js]
    assert fins == sorted(fins) and len(set(fins)) == len(fins)


@pytest.mark.parametrize("cortes", [["2022-06-01", "2022-04-01"], ["2022-04-01", "2022-04-01"]])
def test_cortes_invalidos_levantam_erro(cortes):
    with pytest.raises(ValueError):
        janelas_crescentes(cortes, "2022-12-31")


def test_janela_unitaria_de_um_dia():
    js = janelas_crescentes(["2022-04-01"], "2022-04-01")
    assert len(js) == 1 and len(js[0].dias()) == 1


# ---------------------------------------------------------------- critério 3: métricas e euros

def test_erro_em_euros_formula_e_unidade():
    # previsto 110 (lag 48: alvo constante 100 -> erro 0). Usa serie com salto para erro conhecido.
    a = alvo_de(serie("2022-04-01", "2022-04-10", f=lambda n: np.where(n >= 24 * 5, 200.0, 100.0)))
    p = prever_lag(a, uma_janela("2022-04-06", "2022-04-06"), 48)
    # D = 04-06 (n>=120 -> 200); fonte = 04-04 (n 72..95 -> 100) => erro = -100 kWh
    df = adicionar_erros(p, precos_de("2022-04-01", "2022-04-10", 50.0))
    assert np.allclose(df["erro_kwh"], -100.0)
    assert np.allclose(df["erro_eur"], 100 * 50.0 / 1000)  # 5 EUR
    m = calcular_metricas(df)
    assert m["geral"]["mae_kwh"].iloc[0] == pytest.approx(100.0)
    assert m["geral"]["n"].iloc[0] == 24


def test_preco_so_na_avaliacao_nao_altera_previsao():
    a = alvo_de(serie("2022-04-01", "2022-04-20", f=lambda n: np.sin(n)))
    p = prever_lag(a, uma_janela("2022-04-10", "2022-04-12"), 168)
    d1 = adicionar_erros(p, precos_de("2022-04-01", "2022-04-20", 10.0))
    d2 = adicionar_erros(p, precos_de("2022-04-01", "2022-04-20", 999.0))
    assert np.array_equal(d1["previsto_kwh"], d2["previsto_kwh"])
    assert not np.allclose(d1["erro_eur"], d2["erro_eur"])


def test_metricas_geral_por_is_consumption_e_por_segmento():
    a = alvo_de(serie("2022-04-01", "2022-04-20", county=0, cons=1), serie("2022-04-01", "2022-04-20", county=1, cons=0))
    df = adicionar_erros(prever_lag(a, uma_janela("2022-04-10", "2022-04-12"), 48), precos_de("2022-04-01", "2022-04-20"))
    m = calcular_metricas(df)
    assert set(m) >= {"geral", "por_is_consumption", "por_segmento", "por_janela"}
    assert set(m["por_is_consumption"]["is_consumption"]) == {0, 1}
    assert len(m["por_segmento"]) == 2
    assert m["por_segmento"]["n"].sum() == m["geral"]["n"].iloc[0]


def test_metricas_reproduziveis_sinteticas():
    rng = np.random.default_rng(0)
    a = alvo_de(serie("2022-04-01", "2022-06-01", f=lambda n: rng.random(len(n))))
    pr = precos_de("2022-04-01", "2022-06-01", 77.0)
    js = uma_janela("2022-04-20", "2022-06-01")
    r1, r2 = rodar(a, pr, js), rodar(a, pr, js)
    assert r1["melhor_lag_horas"] == r2["melhor_lag_horas"]
    for lag in r1["previsoes"]:
        pd.testing.assert_frame_equal(r1["previsoes"][lag], r2["previsoes"][lag])
        pd.testing.assert_frame_equal(r1["metricas"][lag]["geral"], r2["metricas"][lag]["geral"])


# ---------------------------------------------------------------- critério 4: duas linhas de base e escolha

def test_escolhe_168_quando_ha_padrao_semanal():
    a = alvo_de(serie("2022-04-01", "2022-05-31", f=lambda n: (n % 168) * 1.0))
    r = rodar(a, precos_de("2022-04-01", "2022-05-31"), uma_janela("2022-04-20", "2022-05-31"))
    assert r["melhor_lag_horas"] == 168
    assert r["mae_linhas_comuns"][168] == pytest.approx(0.0)
    assert set(r["previsoes"]) == {168, 48}


def test_escolhe_48_quando_ha_tendencia_sem_sazonalidade():
    a = alvo_de(serie("2022-04-01", "2022-05-31", f=lambda n: n * 1.0))
    r = rodar(a, precos_de("2022-04-01", "2022-05-31"), uma_janela("2022-04-20", "2022-05-31"))
    assert r["melhor_lag_horas"] == 48
    assert r["mae_linhas_comuns"][48] == pytest.approx(48.0)
    assert r["mae_linhas_comuns"][168] == pytest.approx(168.0)


def test_empate_escolhe_menor_lag_deterministico():
    a = alvo_de(serie("2022-04-01", "2022-05-31", f=lambda n: np.full(len(n), 5.0)))
    r = rodar(a, precos_de("2022-04-01", "2022-05-31"), uma_janela("2022-04-20", "2022-05-31"))
    assert r["melhor_lag_horas"] == 48


# ---------------------------------------------------------------- casos extremos (sintéticos)

def test_segmento_que_aparece_sem_historico_fica_sem_previsao_na_primeira_semana():
    antigo = serie("2022-04-01", "2022-04-30", county=0)
    novo = serie("2022-04-15", "2022-04-30", county=1)
    a = alvo_de(antigo, novo)
    p = prever_lag(a, uma_janela("2022-04-10", "2022-04-30"), 168)
    pn = p[p["county"] == 1]
    assert pn["datetime"].min() == pd.Timestamp("2022-04-15") + pd.Timedelta(hours=168)
    assert len(p[p["county"] == 0]) > 0
    p48 = prever_lag(a, uma_janela("2022-04-10", "2022-04-30"), 48)
    assert p48[p48["county"] == 1]["datetime"].min() == pd.Timestamp("2022-04-17")


def test_segmento_que_some_nao_gera_previsao_depois_do_fim():
    a = alvo_de(serie("2022-04-01", "2022-04-20 23:00", county=0), serie("2022-04-01", "2022-04-12 23:00", county=1))
    p = prever_lag(a, uma_janela("2022-04-10", "2022-04-20"), 48)
    assert p[p["county"] == 1]["datetime"].max() <= pd.Timestamp("2022-04-12 23:00")
    assert p[p["county"] == 0]["datetime"].max() == pd.Timestamp("2022-04-20 23:00")
    assert p.notna().all().all()


def _csv(tmp_path, df):
    c = tmp_path / "train.csv"
    df.to_csv(c, index=False)
    return str(c)


def test_leitura_descarta_nulos_da_troca_de_marco_e_outubro(tmp_path):
    s = serie("2022-03-26", "2022-03-28")
    # ultimo domingo de marco de 2022 = 27; 03h
    s.loc[s["datetime"] == "2022-03-27 03:00", "target"] = np.nan
    out = ler_alvo(_csv(tmp_path, s))
    assert len(out) == len(s) - 1 and out["target"].notna().all()
    s2 = serie("2022-10-29", "2022-10-31")  # domingo 30 de outubro
    s2.loc[s2["datetime"] == "2022-10-30 03:00", "target"] = np.nan
    assert len(ler_alvo(_csv(tmp_path, s2))) == len(s2) - 1


@pytest.mark.parametrize("quando", ["2022-03-27 04:00", "2022-03-26 03:00", "2022-05-10 12:00"])
def test_leitura_recusa_nulo_fora_da_troca(tmp_path, quando):
    s = serie("2022-03-26", "2022-03-28")
    s2 = serie("2022-05-09", "2022-05-11")
    s = pd.concat([s, s2], ignore_index=True)
    s.loc[s["datetime"] == quando, "target"] = np.nan
    with pytest.raises(ValueError):
        ler_alvo(_csv(tmp_path, s))


def test_leitura_recusa_hora_duplicada(tmp_path):
    s = serie("2022-10-29", "2022-10-31")
    dup = pd.concat([s, s[s["datetime"] == "2022-10-30 03:00"]], ignore_index=True)
    with pytest.raises(ValueError, match="duplicado"):
        ler_alvo(_csv(tmp_path, dup))


def test_dia_de_troca_hora_nula_deixa_buraco_e_nao_contamina_vizinhas():
    s = serie("2022-03-20", "2022-04-05 23:00")
    s = s[s["datetime"] != "2022-03-27 03:00"]  # hora nula removida na leitura
    p = prever_lag(alvo_de(s), uma_janela("2022-03-28", "2022-04-05"), 168)
    # 03h de 03-27 e fonte de 04-03 03h: sem previsao; D = 03-27 fora da janela, entao so 04-03 03h falta
    assert pd.Timestamp("2022-04-03 03:00") not in set(p["datetime"])
    assert pd.Timestamp("2022-04-03 02:00") in set(p["datetime"])
    p48 = prever_lag(alvo_de(s), uma_janela("2022-03-28", "2022-04-05"), 48)
    assert pd.Timestamp("2022-03-29 03:00") not in set(p48["datetime"])
    assert pd.Timestamp("2022-04-05 03:00") in set(p48["datetime"])


def _com_erros(precos_valores, erro=10.0):
    """Um dia com erro constante e preços dados (24 valores)."""
    a = alvo_de(serie("2022-04-01", "2022-04-05", f=lambda n: np.where(n >= 72, 10.0 + erro, 10.0)))
    p = prever_lag(a, uma_janela("2022-04-04", "2022-04-04"), 48)
    pr = pd.DataFrame({"datetime": pd.date_range("2022-04-04", periods=24, freq="h"), "preco_eur_mwh": precos_valores})
    return adicionar_erros(p, pr)


def test_preco_negativo_da_erro_eur_negativo_e_formato_aceita():
    precos = [-10.0] * 24
    df = _com_erros(precos)
    assert np.allclose(df["erro_eur"], -10 * 10 / 1000)
    s = para_formato_saida(df)
    validar_formato(s)
    assert (s["erro_eur"] < 0).all()


def test_pico_de_4000_euros():
    precos = [100.0] * 23 + [4000.0]
    df = _com_erros(precos)
    assert df["erro_eur"].iloc[-1] == pytest.approx(10 * 4000 / 1000)
    r = calcular_metricas(df.assign(janela="J1"))["geral"].iloc[0]
    assert r["erro_eur_total"] == pytest.approx(23 * 1.0 + 40.0)
    assert r["erro_eur_total_sem_pico"] == pytest.approx(23 * 1.0)


def test_hora_sem_preco_fica_nula_em_euros_mas_nao_em_kwh():
    precos = [100.0] * 20 + [np.nan] * 4
    df = _com_erros(precos)
    assert df["erro_eur"].isna().sum() == 4 and df["erro_kwh"].notna().all()
    s = para_formato_saida(df)
    validar_formato(s)
    r = calcular_metricas(df.assign(janela="J1"))["geral"].iloc[0]
    assert r["n_sem_preco"] == 4 and r["n"] == 24


def test_hora_totalmente_fora_da_grade_de_precos_nao_derruba():
    df = adicionar_erros(prever_lag(alvo_de(serie("2022-04-01", "2022-04-05")), uma_janela("2022-04-04", "2022-04-04"), 48),
                         precos_de("2022-04-04", "2022-04-04 11:00"))
    assert df["erro_eur"].isna().sum() == 12


def test_precos_duplicados_levantam_erro():
    a = alvo_de(serie("2022-04-01", "2022-04-05"))
    p = prever_lag(a, uma_janela("2022-04-04", "2022-04-04"), 48)
    pr = precos_de("2022-04-04", "2022-04-04 23:00")
    with pytest.raises(ValueError, match="duplicado"):
        adicionar_erros(p, pd.concat([pr, pr.iloc[:1]], ignore_index=True))


def test_primeiros_dias_sem_dados_de_cliente_nao_ha_previsao_antes_da_fonte():
    a = alvo_de(serie("2022-04-01", "2022-04-12"))
    p = prever_lag(a, uma_janela("2022-04-01", "2022-04-12"), 168)
    assert p["datetime"].min() == pd.Timestamp("2022-04-08")


# ---------------------------------------------------------------- critério 5: formato

def _saida_sintetica():
    a = alvo_de(serie("2022-04-01", "2022-04-20", county=12), serie("2022-04-01", "2022-04-20", county=0, cons=0))
    df = adicionar_erros(prever_lag(a, uma_janela("2022-04-10", "2022-04-20"), 48), precos_de("2022-04-01", "2022-04-20"))
    return para_formato_saida(df)


def test_formato_colunas_ordem_e_tipos():
    s = _saida_sintetica()
    assert list(s.columns) == ["data", "hora", "condado", "is_business", "product_type", "is_consumption",
                               "previsto_kwh", "real_kwh", "erro_kwh", "preco_eur_mwh", "erro_eur"]
    assert list(s.columns) == COLUNAS_SAIDA
    validar_formato(s)
    assert 12 in set(s["condado"])  # condado 12 (sem estacao) nao quebra o baseline


@pytest.mark.parametrize("quebra", ["coluna", "ordem_colunas", "hora", "dup", "desordem", "erro_kwh", "erro_eur",
                                    "nulo", "binario", "data_hora"])
def test_validar_formato_rejeita(quebra):
    s = _saida_sintetica()
    if quebra == "coluna":
        s = s.drop(columns=["erro_eur"])
    elif quebra == "ordem_colunas":
        s = s[list(reversed(s.columns))]
    elif quebra == "hora":
        s.loc[0, "hora"] = 24
    elif quebra == "dup":
        s = pd.concat([s, s.iloc[:1]], ignore_index=True)
    elif quebra == "desordem":
        s = s.iloc[::-1].reset_index(drop=True)
    elif quebra == "erro_kwh":
        s.loc[0, "erro_kwh"] += 1
    elif quebra == "erro_eur":
        s.loc[0, "erro_eur"] += 1
    elif quebra == "nulo":
        s.loc[0, "previsto_kwh"] = np.nan
    elif quebra == "binario":
        s.loc[0, "is_consumption"] = 2
    elif quebra == "data_hora":
        s["data"] = s["data"] + pd.Timedelta(hours=1)
    with pytest.raises(ValueError):
        validar_formato(s)


def test_formato_aceita_subconjunto_ordenado():
    s = _saida_sintetica()
    validar_formato(s[s["condado"] == 12])


# ---------------------------------------------------------------- revisão 3: escolha separada da avaliação

def _tres_janelas():
    return janelas_crescentes(["2022-04-20", "2022-05-10", "2022-05-25"], "2022-06-10")


def _alvo_semanal_e_depois_tendencia():
    # ate 2022-05-24 padrao semanal exato (lag 168 acerta, 48 erra); depois tendencia linear (48 erra 48, 168 erra 168)
    idx = pd.date_range("2022-04-01", "2022-06-10 23:00", freq="h")
    n = np.arange(len(idx), dtype=float)
    corte = (pd.Timestamp("2022-05-25") - idx[0]) / pd.Timedelta(hours=1)
    y = np.where(n < corte, (n % 168) * 1.0, 1000.0 + n * 10.0)
    return alvo_de(pd.DataFrame({"county": 0, "is_business": 0, "product_type": 1, "is_consumption": 1,
                                 "datetime": idx, "target": y}))


def test_escolha_usa_so_primeiras_ceil_n_meio_janelas_e_avaliacao_as_demais():
    a = _alvo_semanal_e_depois_tendencia()
    pr = precos_de("2022-04-01", "2022-06-10 23:00")
    r = rodar(a, pr, _tres_janelas())  # n=3 -> ceil(3/2)=2 na escolha
    assert r["janelas_escolha"] == ["J1", "J2"] and r["janelas_avaliacao"] == ["J3"]
    assert r["mae_escolha"][168] < r["mae_escolha"][48]
    assert r["melhor_lag_horas"] == 168
    # fora da amostra de escolha o outro lag seria melhor: a avaliacao nao participa da escolha
    assert r["mae_avaliacao"][48] < r["mae_avaliacao"][168]


@pytest.mark.parametrize("n,esc,ava", [(2, ["J1"], ["J2"]), (4, ["J1", "J2"], ["J3", "J4"]), (5, ["J1", "J2", "J3"], ["J4", "J5"])])
def test_particao_escolha_avaliacao_para_varios_n(n, esc, ava):
    cortes = [str(d.date()) for d in pd.date_range("2022-04-15", periods=n, freq="7D")]
    js = janelas_crescentes(cortes, "2022-06-10")
    a = alvo_de(serie("2022-04-01", "2022-06-10 23:00", f=lambda x: (x % 168) * 1.0))
    r = rodar(a, precos_de("2022-04-01", "2022-06-10 23:00"), js)
    assert r["janelas_escolha"] == esc and r["janelas_avaliacao"] == ava


def test_uma_janela_escolha_e_avaliacao_coincidem():
    a = alvo_de(serie("2022-04-01", "2022-05-31", f=lambda n: (n % 168) * 1.0))
    r = rodar(a, precos_de("2022-04-01", "2022-05-31"), uma_janela("2022-04-20", "2022-05-31"))
    assert r["janelas_escolha"] == r["janelas_avaliacao"] == ["J1"]
    assert r["mae_escolha"] == r["mae_avaliacao"]


def test_mae_escolha_e_avaliacao_batem_com_calculo_independente():
    a = _alvo_semanal_e_depois_tendencia()
    pr = precos_de("2022-04-01", "2022-06-10 23:00")
    js = _tres_janelas()
    r = rodar(a, pr, js)
    comum = set(zip(r["previsoes"][168]["datetime"])) & set(zip(r["previsoes"][48]["datetime"]))
    for lag in (168, 48):
        df = r["previsoes"][lag]
        df = df[df["datetime"].isin([c[0] for c in comum])]
        e = df["erro_kwh"].abs()
        assert r["mae_escolha"][lag] == pytest.approx(e[df["janela"].isin(["J1", "J2"])].mean())
        assert r["mae_avaliacao"][lag] == pytest.approx(e[df["janela"] == "J3"].mean())


def test_prever_lag_rejeita_chave_duplicada():
    a = alvo_de(serie("2022-04-01", "2022-04-20"))
    dup = pd.concat([a, a.iloc[[100]]], ignore_index=True)
    for lag in (48, 168):
        with pytest.raises(ValueError, match="duplicado"):
            prever_lag(dup, uma_janela("2022-04-10", "2022-04-12"), lag)


def test_mesma_hora_em_segmentos_diferentes_nao_e_duplicata():
    a = alvo_de(serie("2022-04-01", "2022-04-20", county=0), serie("2022-04-01", "2022-04-20", county=1),
                serie("2022-04-01", "2022-04-20", county=1, cons=0))
    p = prever_lag(a, uma_janela("2022-04-10", "2022-04-12"), 48)
    assert not p.duplicated(CHAVE + ["datetime"]).any() and len(p) == 3 * 72


def test_fim_dados_anterior_ao_ultimo_corte_levanta_erro():
    with pytest.raises(ValueError, match="fim_dados"):
        janelas_crescentes(["2022-04-01", "2022-06-01"], "2022-05-31")
    with pytest.raises(ValueError, match="fim_dados"):
        janelas_crescentes(["2022-04-01"], "2022-03-31")


def test_fim_dados_igual_ao_ultimo_corte_e_aceito():
    js = janelas_crescentes(["2022-04-01", "2022-06-01"], "2022-06-01")
    assert js[-1].inicio == js[-1].fim == pd.Timestamp("2022-06-01")


@pytest.mark.parametrize("quando", ["2021-10-31 03:00", "2022-03-27 03:00", "2022-10-30 03:00", "2023-03-26 03:00"])
def test_nulos_aceitos_nos_quatro_dias_reais_de_troca(tmp_path, quando):
    d = pd.Timestamp(quando)
    s = serie(d - pd.Timedelta(days=1), d + pd.Timedelta(days=1))
    s.loc[s["datetime"] == d, "target"] = np.nan
    assert len(ler_alvo(_csv(tmp_path, s))) == len(s) - 1


@pytest.mark.parametrize("quando", [
    "2022-03-20 03:00",  # domingo de marco que nao e o ultimo
    "2022-04-03 03:00",  # domingo de abril
    "2022-10-23 03:00",  # domingo de outubro que nao e o ultimo
    "2022-03-27 02:00", "2022-10-30 02:00",  # hora errada no dia certo
    "2022-03-28 03:00",  # dia seguinte a troca
    "2022-11-27 03:00",  # ultimo domingo de outro mes
])
def test_nulos_fora_da_troca_levantam_erro_inclusive_perto_dela(tmp_path, quando):
    d = pd.Timestamp(quando)
    s = serie(d.normalize() - pd.Timedelta(days=1), d.normalize() + pd.Timedelta(days=1, hours=23))
    s.loc[s["datetime"] == d, "target"] = np.nan
    with pytest.raises(ValueError, match="fora das 03h"):
        ler_alvo(_csv(tmp_path, s))


def test_nulo_da_troca_junto_com_nulo_indevido_levanta_erro(tmp_path):
    s = pd.concat([serie("2022-03-26", "2022-03-28"), serie("2022-05-09", "2022-05-11")], ignore_index=True)
    s.loc[s["datetime"].isin(pd.to_datetime(["2022-03-27 03:00", "2022-05-10 12:00"])), "target"] = np.nan
    with pytest.raises(ValueError, match="1 alvos nulos"):
        ler_alvo(_csv(tmp_path, s))


def test_validador_aceita_subconjuntos_ordenados_com_indice_arbitrario():
    s = _saida_sintetica()
    for sub in (s[s["condado"] == 12], s[s["is_consumption"] == 0], s.iloc[5:50], s.iloc[::3], s.iloc[[7]]):
        validar_formato(sub)  # indice original preservado (nao e 0..n-1)
    assert s[s["condado"] == 12].index[0] != 0


def test_validador_continua_rejeitando_subconjunto_desordenado_ou_com_duplicata():
    s = _saida_sintetica()
    with pytest.raises(ValueError, match="fora de ordem"):
        validar_formato(s[s["condado"] == 12].iloc[::-1])
    with pytest.raises(ValueError, match="duplicada"):
        validar_formato(pd.concat([s.iloc[:5], s.iloc[:1]]))


def test_erro_eur_total_sem_pico_limite_exato_nulo_e_negativo():
    # 4000 exato sai; 3999,99 entra; preco nulo nao soma; negativo entra (custo liquido)
    precos = [4000.0, 3999.99, -10.0, np.nan] + [100.0] * 20
    df = _com_erros(precos)
    r = calcular_metricas(df.assign(janela="J1"))["geral"].iloc[0]
    esperado_sem = 10 * (3999.99 - 10.0 + 20 * 100.0) / 1000
    assert r["erro_eur_total_sem_pico"] == pytest.approx(esperado_sem)
    assert r["erro_eur_total"] == pytest.approx(esperado_sem + 10 * 4000.0 / 1000)
    assert r["n_sem_preco"] == 1


def test_erro_eur_total_sem_pico_em_todas_as_tabelas_e_igual_ao_total_sem_pico():
    df = _com_erros([100.0] * 24).assign(janela="J1")
    m = calcular_metricas(df)
    for nome, t in m.items():
        assert "erro_eur_total_sem_pico" in t.columns, nome
        assert (t["erro_eur_total_sem_pico"] == t["erro_eur_total"]).all(), nome


# ---------------------------------------------------------------- dados reais

@pytest.fixture(scope="module")
def execucao(tmp_path_factory):
    saida1 = tmp_path_factory.mktemp("saida1")
    saida2 = tmp_path_factory.mktemp("saida2")
    env = {**os.environ, "PYTHONPATH": str(RAIZ / "src")}
    for s in (saida1, saida2):
        r = subprocess.run([sys.executable, "-m", "validacao.executar", "--dados", str(DADOS), "--saida", str(s)],
                           cwd=RAIZ, env=env, capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
    return saida1, saida2


@precisa_dados
def test_real_leitura_descarta_exatamente_os_nulos_da_troca():
    bruto = pd.read_csv(DADOS / "train.csv", usecols=["target"])
    n_nulos = int(bruto["target"].isna().sum())
    assert n_nulos == 528
    a = ler_alvo(str(DADOS / "train.csv"))
    assert len(a) == len(bruto) - 528
    assert a["target"].notna().all()
    assert not a.duplicated(CHAVE + ["datetime"]).any()
    assert list(a.columns) == CHAVE + ["datetime", "target"]
    assert (a["target"] >= 0).all()


@precisa_dados
def test_real_nulos_sao_03h_dos_4_dias_de_troca():
    b = pd.read_csv(DADOS / "train.csv", usecols=["datetime", "target"], parse_dates=["datetime"])
    n = b[b["target"].isna()]["datetime"]
    assert set(n.dt.hour) == {3}
    assert sorted(n.dt.date.astype(str).unique()) == ["2021-10-31", "2022-03-27", "2022-10-30", "2023-03-26"]


@precisa_dados
def test_real_executar_gera_parquet_no_formato_e_nao_toca_resultados(execucao):
    saida1, _ = execucao
    p = saida1 / "previsoes_baseline.parquet"
    assert p.exists() and (saida1 / "baseline_metricas.json").exists()
    s = pd.read_parquet(p)
    assert list(s.columns) == COLUNAS_SAIDA
    validar_formato(s)
    assert s["data"].min() >= pd.Timestamp("2022-04-01") and s["data"].max() <= pd.Timestamp("2023-05-31")
    assert s["condado"].nunique() == 16 and 12 in set(s["condado"])
    assert set(s["is_consumption"]) == {0, 1}
    assert s["hora"].between(0, 23).all()


@precisa_dados
def test_real_parquet_contagens_batem_com_json_e_documentacao(execucao):
    saida1, _ = execucao
    s = pd.read_parquet(saida1 / "previsoes_baseline.parquet")
    j = json.loads((saida1 / "baseline_metricas.json").read_text())
    melhor = j["melhor_lag_horas"]
    assert melhor in (48, 168)
    assert len(s) == j["cobertura"][f"lag{melhor}h"]["n_previstas"]
    assert j["n_alvo_nas_janelas"] == 1_367_540
    assert j["cobertura"]["lag168h"]["n_previstas"] == 1_362_340
    assert j["cobertura"]["lag48h"]["n_previstas"] == 1_365_544
    assert set(j["cobertura"]) == {"lag168h", "lag48h"}
    # melhor lag e o de menor MAE nas linhas comuns
    mae = j["mae_kwh_nas_linhas_comuns"]
    assert min(mae, key=mae.get) == f"lag{melhor}h"
    # horas sem preco: 2.990 linhas (documentado)
    assert int(s["erro_eur"].isna().sum()) == int(s["preco_eur_mwh"].isna().sum())
    g = j["metricas"][f"lag{melhor}h"]["geral"][0]
    assert g["n"] == len(s)
    assert g["mae_kwh"] == pytest.approx(s["erro_kwh"].abs().mean(), rel=1e-9)
    assert g["erro_eur_total"] == pytest.approx(s["erro_eur"].sum(), rel=1e-9)
    assert g["n_sem_preco"] == int(s["erro_eur"].isna().sum())


@precisa_dados
def test_real_janelas_cobrem_abril_a_setembro_nos_dados(execucao):
    saida1, _ = execucao
    j = json.loads((saida1 / "baseline_metricas.json").read_text())
    assert set(range(4, 10)) <= set(j["meses_cobertos"])
    s = pd.read_parquet(saida1 / "previsoes_baseline.parquet", columns=["data"])
    meses = set(s["data"].dt.month)
    assert set(range(4, 10)) <= meses
    ini = {x["nome"]: x["inicio"] for x in j["janelas"]}
    assert len(j["janelas"]) == 7 and ini["J1"] == "2022-04-01"


@precisa_dados
def test_real_metricas_reproduziveis_duas_execucoes_identicas(execucao):
    a, b = execucao
    assert (a / "baseline_metricas.json").read_bytes() == (b / "baseline_metricas.json").read_bytes()
    pd.testing.assert_frame_equal(pd.read_parquet(a / "previsoes_baseline.parquet"),
                                  pd.read_parquet(b / "previsoes_baseline.parquet"))


@precisa_dados
def test_real_metricas_batem_com_json_versionado(execucao):
    saida1, _ = execucao
    versionado = RAIZ / "resultados" / "baseline_metricas.json"
    if not versionado.exists():
        pytest.skip("resultados/baseline_metricas.json ausente")
    assert (saida1 / "baseline_metricas.json").read_bytes() == versionado.read_bytes()


@precisa_dados
def test_real_erro_em_euros_pico_e_preco_negativo(execucao):
    saida1, _ = execucao
    s = pd.read_parquet(saida1 / "previsoes_baseline.parquet")
    ok = s["preco_eur_mwh"].notna()
    esperado = s["erro_kwh"].abs() * s["preco_eur_mwh"] / 1000
    assert np.allclose(s.loc[ok, "erro_eur"], esperado[ok], atol=1e-9)
    # pico de 4.000 EUR/MWh em 2022-08-17 18h local
    pico = s[(s["data"] == "2022-08-17") & (s["hora"] == 18)]
    assert len(pico) > 0 and (pico["preco_eur_mwh"] == 4000.0).all()
    assert np.allclose(pico["erro_eur"], pico["erro_kwh"].abs() * 4.0)
    # preco negativo -> erro_eur <= 0 (e <0 quando erro_kwh != 0)
    neg = s[s["preco_eur_mwh"] < 0]
    assert 0 < neg["hora"].count() and (neg["erro_eur"] <= 0).all()
    # ultimo dia: horas 1..23 de 2023-05-31 sem preco, 2.990 linhas
    sem = s[~ok]
    assert len(sem) == 2990
    assert (sem["data"] == "2023-05-31").all() and (sem["hora"] >= 1).all()
    # nenhum NaN em kWh
    assert s[["previsto_kwh", "real_kwh", "erro_kwh"]].notna().all().all()


@precisa_dados
def test_real_condado_12_presente_e_sem_previsao_nula(execucao):
    saida1, _ = execucao
    s = pd.read_parquet(saida1 / "previsoes_baseline.parquet")
    c12 = s[s["condado"] == 12]
    assert len(c12) > 0 and c12["previsto_kwh"].notna().all()


@precisa_dados
def test_real_relogio_sem_vazamento_nos_dados_reais():
    a = ler_alvo(str(DADOS / "train.csv"))
    for lag in (168, 48):
        p = prever_lag(a, janelas_padrao(), lag)
        verificar_relogio(p)
        assert (p["data_alvo_usada"] <= p["datetime"].dt.normalize() - pd.Timedelta(days=2)).all()
        # a fonte e exatamente a hora lag antes
        assert ((p["datetime"] - pd.to_timedelta(lag, unit="h")).dt.normalize() == p["data_alvo_usada"]).all()


@precisa_dados
def test_real_segmento_novo_e_segmento_que_some_nos_dados():
    a = ler_alvo(str(DADOS / "train.csv"))
    p = prever_lag(a, janelas_padrao(), 168)
    g = a.groupby(CHAVE)["datetime"].agg(["min", "max"])
    novos = g[g["min"] > pd.Timestamp("2022-04-01")]
    p1 = p.groupby(CHAVE)["datetime"].min()
    for k in novos.index[:50]:
        assert p1.loc[k] >= novos.loc[k, "min"] + pd.Timedelta(hours=168)
    # nenhuma previsao depois do ultimo alvo da unidade
    fim = p.groupby(CHAVE)["datetime"].max()
    assert (fim <= g.loc[fim.index, "max"]).all()


@precisa_dados
def test_real_json_tem_escolha_separada_e_pico(execucao):
    saida1, _ = execucao
    j = json.loads((saida1 / "baseline_metricas.json").read_text())
    assert j["janelas_escolha"] == ["J1", "J2", "J3", "J4"] and j["janelas_avaliacao"] == ["J5", "J6", "J7"]
    assert set(j["mae_kwh_escolha"]) == set(j["mae_kwh_avaliacao"]) == {"lag168h", "lag48h"}
    melhor = f"lag{j['melhor_lag_horas']}h"
    assert min(j["mae_kwh_escolha"], key=j["mae_kwh_escolha"].get) == melhor
    # o lag escolhido tambem vence fora da amostra de escolha
    assert min(j["mae_kwh_avaliacao"], key=j["mae_kwh_avaliacao"].get) == melhor
    g = j["metricas"][melhor]["geral"][0]
    assert g["erro_eur_total_sem_pico"] < g["erro_eur_total"]


@precisa_dados
def test_real_sem_pico_bate_com_parquet(execucao):
    saida1, _ = execucao
    s = pd.read_parquet(saida1 / "previsoes_baseline.parquet")
    j = json.loads((saida1 / "baseline_metricas.json").read_text())
    g = j["metricas"][f"lag{j['melhor_lag_horas']}h"]["geral"][0]
    assert g["erro_eur_total_sem_pico"] == pytest.approx(s.loc[s["preco_eur_mwh"] < 4000.0, "erro_eur"].sum(), rel=1e-9)
    assert (s["preco_eur_mwh"] >= 4000.0).sum() > 0


@precisa_dados
def test_real_validador_aceita_subconjunto_do_parquet(execucao):
    saida1, _ = execucao
    s = pd.read_parquet(saida1 / "previsoes_baseline.parquet")
    validar_formato(s[s["condado"] == 12])
    validar_formato(s[(s["data"] >= "2022-08-01") & (s["data"] < "2022-09-01") & (s["is_consumption"] == 1)])
