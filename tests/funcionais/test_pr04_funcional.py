"""QA funcional do PR-04 (delta da revisão 1): `prever(D)` com e sem alvo e `validar_formato`.

Usa os dados reais de `data/processado/` (pulado se ausentes). Treina com poucas árvores (20) e nunca grava em resultados/.
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))

from modelo import modelo as M  # noqa: E402
from modelo import leitura  # noqa: E402
from validacao.formato import COLUNAS_SAIDA, CHAVE_SAIDA, gravar, validar_formato  # noqa: E402

DADOS = RAIZ / "data" / "processado"
BASE = RAIZ / "resultados" / "previsoes_baseline.parquet"
pytestmark = pytest.mark.skipif(not (DADOS / "alvo.parquet").exists(), reason="data/processado/ ausente")

ATE = "2022-09-29"


@pytest.fixture(scope="module")
def bases():
    return leitura.carregar(DADOS)


@pytest.fixture(scope="module")
def modelo(bases):
    return M.treinar_de_bases(bases, ATE, n_arvores=20)


@pytest.fixture(scope="module")
def p_com(modelo):
    return M.prever("2022-10-01", modelo)


def sem_alvo_de(bases, D):
    """Bases com o alvo cortado antes de D (como em produção)."""
    return {**bases, "alvo": bases["alvo"][bases["alvo"]["datetime"] < pd.Timestamp(D)]}


# ---- (1) dia com alvo
def test_dia_com_alvo_sem_nulos_e_formato(p_com):
    validar_formato(p_com)
    assert list(p_com.columns) == COLUNAS_SAIDA
    assert p_com[["previsto_kwh", "real_kwh", "erro_kwh", "erro_eur"]].notna().all().all()
    assert len(p_com) == 24 * 2 * p_com[CHAVE_SAIDA[2:4] + ["product_type"]].drop_duplicates().shape[0]


def test_dia_com_alvo_mesmo_esquema_do_baseline(p_com):
    b = pd.read_parquet(BASE)
    assert list(b.columns) == list(p_com.columns)
    assert (b.dtypes == p_com.dtypes).all(), (b.dtypes, p_com.dtypes)
    bd = b[b["data"] == "2022-10-01"]
    if len(bd):  # mesma chave e ordem quando o baseline cobre o dia
        assert bd[CHAVE_SAIDA].reset_index(drop=True).equals(p_com[CHAVE_SAIDA])


# ---- (2) dia sem alvo
def test_dia_sem_alvo_nulos_juntos_e_aceito(bases, modelo, p_com):
    p = M.prever("2022-10-01", modelo, bases=sem_alvo_de(bases, "2022-10-01"))
    validar_formato(p)
    assert p[["real_kwh", "erro_kwh", "erro_eur"]].isna().all().all()
    assert p["previsto_kwh"].notna().all()
    assert p[CHAVE_SAIDA].equals(p_com[CHAVE_SAIDA])
    np.testing.assert_array_equal(p["previsto_kwh"].to_numpy(), p_com["previsto_kwh"].to_numpy())


def test_alem_do_fim_dos_dados(bases):
    """A foto de clientes acaba em 2023-05-29: o último D com foto de D-2 é 2023-05-31 (que já tem alvo).
    Nos dados reais não há dia sem alvo além do fim; 2023-06-01 e 2023-06-02 recusam com erro claro."""
    m = M.treinar_de_bases(bases, "2023-05-29", n_arvores=20)
    for D in ["2023-06-01", "2023-06-02"]:
        with pytest.raises(ValueError, match="sem foto do cliente"):
            M.prever(D, m)
    p = M.prever("2023-05-31", m, bases=sem_alvo_de(bases, "2023-05-31"))
    validar_formato(p)
    assert p["real_kwh"].isna().all() and p["erro_eur"].isna().all() and len(p) > 0


# ---- (3) bordas
@pytest.mark.parametrize("D,n_horas", [("2022-10-30", 23), ("2023-03-26", 23)])
def test_troca_de_horario(modelo, bases, D, n_horas):
    m = modelo if D < "2023" else M.treinar_de_bases(bases, "2023-03-24", n_arvores=20)
    p = M.prever(D, m)
    validar_formato(p)
    assert sorted(p["hora"].unique()) == [h for h in range(24) if h != 3]
    assert p["hora"].nunique() == n_horas
    assert not p.duplicated(CHAVE_SAIDA).any()


@pytest.mark.parametrize("D", ["2021-09-01", "2021-09-02"])
def test_dia_sem_foto_de_clientes_erro_claro(modelo, D):
    with pytest.raises(ValueError):
        M.prever(D, modelo)


def test_segmento_que_some_da_foto(bases, modelo):
    c = bases["cliente"]
    D2 = pd.Timestamp("2022-09-29")
    seg = c[c["date"] == D2].iloc[0]
    some = (c["date"] == D2) & (c["county"] == seg["county"]) & (c["is_business"] == seg["is_business"]) & (c["product_type"] == seg["product_type"])
    p0 = M.prever("2022-10-01", modelo)
    p1 = M.prever("2022-10-01", modelo, bases={**bases, "cliente": c[~some]})
    validar_formato(p1)
    assert len(p1) == len(p0) - 48
    k = (p1.condado == seg["county"]) & (p1.is_business == seg["is_business"]) & (p1.product_type == seg["product_type"])
    assert not k.any()


# ---- (4) validar_formato
@pytest.mark.parametrize("mut,trecho", [
    (lambda s: s.__setitem__("previsto_kwh", s["previsto_kwh"].where(s.index != 0)), "previsto"),
    (lambda s: s.__setitem__("erro_kwh", s["erro_kwh"].where(s.index != 0)), "nulos juntos"),
    (lambda s: s.__setitem__("real_kwh", s["real_kwh"].where(s.index != 0)), "nulos juntos"),
    (lambda s: s.__setitem__("erro_kwh", s["erro_kwh"] + 1.0), "erro_kwh"),
    (lambda s: s.__setitem__("erro_eur", s["erro_eur"] + 1.0), "erro_eur"),
])
def test_validar_formato_recusa(p_com, mut, trecho):
    s = p_com.copy()
    mut(s)
    with pytest.raises(ValueError, match=trecho):
        validar_formato(s)


def test_validar_formato_recusa_duplicada_e_desordem(p_com):
    s = p_com.copy()
    s.iloc[1] = s.iloc[0]
    with pytest.raises(ValueError):
        validar_formato(s)
    with pytest.raises(ValueError, match="fora de ordem"):
        validar_formato(p_com.iloc[::-1].reset_index(drop=True))


def test_ponto_fraco_r1_2_gravar_aceita_alvo_nulo(p_com, tmp_path):
    """Achado R1-2 da verificação: gravar() aceita arquivo de avaliação com alvo nulo (relato, não correção)."""
    s = p_com.copy()
    s.loc[:299, ["real_kwh", "erro_kwh", "erro_eur"]] = np.nan
    gravar(s, str(tmp_path / "x.parquet"))  # aceito: confirma o ponto fraco
    assert (tmp_path / "x.parquet").exists()


# ---- (5) preços extremos no erro em euros
def test_erro_eur_preco_negativo_e_pico(bases, modelo):
    pr = bases["precos"]
    neg = pr[pr["preco_eur_mwh"] < 0].iloc[0]["datetime"]
    D = neg.normalize()
    m = M.treinar_de_bases(bases, D - pd.Timedelta(days=2), n_arvores=20)
    for dia, h, preco in [(D, neg.hour, float(pr.loc[pr.datetime == neg, "preco_eur_mwh"].iloc[0])),
                          (pd.Timestamp("2022-08-17"), 18, 4000.0)]:
        mm = m if dia == D else M.treinar_de_bases(bases, "2022-08-15", n_arvores=20)
        p = M.prever(dia, mm)
        validar_formato(p)
        x = p[(p.hora == h) & p.real_kwh.notna()]
        assert len(x) > 0 and (x["preco_eur_mwh"] == preco).all()
        np.testing.assert_allclose(x["erro_eur"], x["erro_kwh"].abs() * preco / 1000)
        if preco > 0:
            assert (x["erro_eur"] >= 0).all()


# ---- contrato
def test_treinar_sem_ate_falha():
    with pytest.raises(TypeError):
        M.treinar(DADOS)


def test_prever_recusa_modelo_com_ate_maior_que_d_menos_2(modelo):
    # modelo até 2022-09-29: D=2022-10-01 é o limite (ok); D=2022-09-30 exige ate <= 2022-09-28
    with pytest.raises(ValueError, match="só vale alvo até"):
        M.prever("2022-09-30", modelo)
