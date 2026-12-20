"""Roda o painel de verdade com o AppTest do Streamlit, sobre parquets sintéticos."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from conftest import previsoes_sinteticas  # noqa: E402

PAINEL = str(Path(__file__).resolve().parents[2] / "app" / "painel.py")


def roda(monkeypatch, pasta):
    monkeypatch.setenv("RESULTADOS_DIR", str(pasta))
    at = AppTest.from_file(PAINEL, default_timeout=60)
    at.run()
    return at


def test_sem_resultados_mostra_aviso_e_nao_quebra(tmp_path, monkeypatch):
    at = roda(monkeypatch, tmp_path)
    assert not at.exception
    assert any("Ainda não há" in i.value for i in at.info)


def test_com_a_baseline_mostra_metricas_e_grafico(pasta_resultados, monkeypatch):
    at = roda(monkeypatch, pasta_resultados)
    assert not at.exception
    rotulos = [m.label for m in at.metric]
    assert "MAE (kWh)" in rotulos and any("sem a hora de 4.000" in r for r in rotulos)
    assert len(at.get("vega_lite_chart")) == 1
    assert len(at.dataframe) == 0  # só uma fonte: sem tabela de comparação


def test_com_modelo_e_baseline_mostra_a_comparacao(pasta_resultados, monkeypatch):
    previsoes_sinteticas(fator_erro=0.5).to_parquet(pasta_resultados / "previsoes_modelo.parquet", index=False)
    at = roda(monkeypatch, pasta_resultados)
    assert not at.exception
    assert len(at.dataframe) == 1
    assert at.selectbox[0].value == "modelo"


def test_filtro_sem_linhas_avisa(pasta_resultados, monkeypatch):
    at = roda(monkeypatch, pasta_resultados)
    at.multiselect[0].set_value([]).run()  # nenhum condado
    assert not at.exception
    assert any("Nenhuma linha" in w.value for w in at.warning)


def test_arquivo_corrompido_nao_derruba_o_painel(tmp_path, monkeypatch):
    (tmp_path / "previsoes_baseline.parquet").write_bytes(b"nao e parquet")
    at = roda(monkeypatch, tmp_path)
    assert not at.exception
    assert any("Não consegui ler" in w.value for w in at.warning)
