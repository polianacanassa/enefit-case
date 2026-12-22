import pandas as pd
import pytest

import dados_painel as dp
from conftest import previsoes_sinteticas


def test_listar_fontes_so_pega_previsoes_parquet(tmp_path):
    for nome in ("previsoes_baseline.parquet", "previsoes_modelo.parquet", "outro.parquet", "previsoes_x.csv"):
        (tmp_path / nome).write_bytes(b"")
    assert list(dp.listar_fontes(tmp_path)) == ["baseline", "modelo"]
    assert dp.listar_fontes(tmp_path / "nao_existe") == {}


def test_carregar_valida_colunas(tmp_path):
    previsoes_sinteticas().drop(columns="erro_eur").to_parquet(tmp_path / "previsoes_a.parquet", index=False)
    with pytest.raises(ValueError, match="colunas ausentes"):
        dp.carregar(tmp_path / "previsoes_a.parquet")


def test_filtros_por_condado_segmento_consumo_e_periodo():
    df = previsoes_sinteticas()
    assert set(dp.filtrar(df, condados=[1])["condado"]) == {1}
    assert set(dp.filtrar(df, segmentos=[(1, 3)])["is_business"]) == {1}
    assert set(dp.filtrar(df, consumo=0)["is_consumption"]) == {0}
    assert set(dp.filtrar(df, consumo=1)["is_consumption"]) == {1}
    p = dp.filtrar(df, inicio="2022-06-02", fim="2022-06-02")
    assert set(p["data"]) == {pd.Timestamp("2022-06-02")}
    assert len(dp.filtrar(df)) == len(df)
    assert dp.filtrar(df, condados=[99]).empty


def test_metricas_mae_e_erro_em_euros_com_e_sem_pico():
    df = previsoes_sinteticas()
    m = dp.metricas(df)
    assert m["n"] == len(df)
    assert m["mae_kwh"] == pytest.approx(df["erro_kwh"].abs().mean())
    assert m["erro_eur_total"] == pytest.approx(df["erro_eur"].sum())
    pico = df.loc[df["preco_eur_mwh"] == 4000.0, "erro_eur"].sum()
    assert pico > 0
    assert m["erro_eur_total_sem_pico"] == pytest.approx(df["erro_eur"].sum() - pico)
    assert m["n_sem_preco"] == 0


def test_metricas_com_hora_sem_preco_e_vazio():
    df = previsoes_sinteticas()
    df.loc[df.index[:10], ["preco_eur_mwh", "erro_eur"]] = float("nan")
    assert dp.metricas(df)["n_sem_preco"] == 10
    assert dp.metricas(df.iloc[0:0])["mae_kwh"] is None


def test_serie_horaria_para_periodo_curto_e_diaria_para_longo():
    curto = dp.serie_previsto_real(previsoes_sinteticas(dias=3))
    assert len(curto) == 72
    longo = dp.serie_previsto_real(previsoes_sinteticas(dias=20, condados=(0,)))
    assert len(longo) == 20
    assert dp.serie_previsto_real(previsoes_sinteticas().iloc[0:0]).empty


def test_comparar_usa_so_as_linhas_em_comum():
    a = previsoes_sinteticas(fator_erro=1.0)
    b = previsoes_sinteticas(fator_erro=3.0).iloc[: len(a) // 2]
    t = dp.comparar({"baseline": a, "modelo": b})
    assert list(t.index) == ["baseline", "modelo"]
    assert t.loc["baseline", "n"] == t.loc["modelo", "n"] == len(b)


def test_rotulo_segmento():
    assert dp.rotulo_segmento(0, 1) == "residencial · produto 1"
    assert dp.rotulo_segmento(1, 3) == "empresa · produto 3"


def test_linha_sem_real_nao_conta_como_sem_preco_nem_infla_o_previsto():
    df = previsoes_sinteticas(dias=1)
    sem_real = df.index[(df["hora"] == 3) & (df["condado"] == 0)]
    df.loc[sem_real, ["real_kwh", "erro_kwh", "erro_eur"]] = float("nan")
    m = dp.metricas(df)
    assert (m["n_sem_preco"], m["n_sem_real"]) == (0, len(sem_real))
    serie = dp.serie_previsto_real(df)
    hora = df[(df["hora"] == 3) & (df["condado"] == 1)]
    assert serie["previsto_kwh"].iloc[3] == pytest.approx(hora["previsto_kwh"].sum())
    assert serie["real_kwh"].iloc[3] == pytest.approx(hora["real_kwh"].sum())


def test_dia_sem_real_nenhum_mostra_so_o_previsto():
    df = previsoes_sinteticas(dias=1).assign(real_kwh=float("nan"))
    serie = dp.serie_previsto_real(df)
    assert serie["previsto_kwh"].notna().all() and serie["real_kwh"].isna().all()
