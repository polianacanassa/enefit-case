import subprocess
import types

import pandas as pd
import pytest

import job
from conftest import previsoes_sinteticas


def test_nao_baixa_quando_train_csv_existe(tmp_path, monkeypatch):
    (tmp_path / "train.csv").write_text("x")
    chamadas = []
    monkeypatch.setattr(job, "baixar", lambda d: chamadas.append(d))
    monkeypatch.setattr(job, "rodar_baseline", lambda d, s: None)
    monkeypatch.setattr(job, "modulo_existe", lambda n: False)
    monkeypatch.setenv("DADOS_DIR", str(tmp_path))
    monkeypatch.setenv("RESULTADOS_DIR", str(tmp_path / "res"))
    assert job.main() == 0
    assert chamadas == []


def test_baixa_quando_data_vazio(tmp_path, monkeypatch):
    chamadas = []
    monkeypatch.setattr(job, "baixar", lambda d: chamadas.append(d))
    monkeypatch.setattr(job, "rodar_baseline", lambda d, s: None)
    monkeypatch.setattr(job, "modulo_existe", lambda n: False)
    monkeypatch.setenv("DADOS_DIR", str(tmp_path / "vazio"))
    monkeypatch.setenv("RESULTADOS_DIR", str(tmp_path / "res"))
    job.main()
    assert chamadas == [tmp_path / "vazio"]


def test_baixar_chama_o_script_e_falha_se_nao_aparecer_o_train(tmp_path, monkeypatch):
    comandos = []
    monkeypatch.setattr(subprocess, "run", lambda cmd, check: comandos.append(cmd))
    with pytest.raises(RuntimeError, match="train.csv"):
        job.baixar(tmp_path)
    assert comandos[0][0] == "bash" and comandos[0][1].endswith("scripts/baixar_dados.sh")


def test_falha_do_download_derruba_o_job(tmp_path, monkeypatch):
    def falha(cmd, check):
        raise subprocess.CalledProcessError(1, cmd)

    monkeypatch.setattr(subprocess, "run", falha)
    monkeypatch.setenv("DADOS_DIR", str(tmp_path / "vazio"))
    monkeypatch.setenv("RESULTADOS_DIR", str(tmp_path / "res"))
    with pytest.raises(subprocess.CalledProcessError):
        job.main()


def test_sem_modelo_so_a_baseline(tmp_path, monkeypatch):
    (tmp_path / "train.csv").write_text("x")
    chamadas = []
    monkeypatch.setattr(job, "rodar_baseline", lambda d, s: chamadas.append("baseline"))
    monkeypatch.setattr(job, "rodar_modelo", lambda d, s, dia: chamadas.append("modelo"))
    monkeypatch.setattr(job, "modulo_existe", lambda n: False)
    monkeypatch.setenv("DADOS_DIR", str(tmp_path))
    monkeypatch.setenv("RESULTADOS_DIR", str(tmp_path / "res"))
    job.main()
    assert chamadas == ["baseline"]


def test_com_modelo_roda_treinar_e_prever_e_grava_parquet_valido(tmp_path, monkeypatch):
    from validacao.formato import para_formato_saida  # noqa: F401  (garante o contrato de formato)

    prev = previsoes_sinteticas(dias=2, condados=(0,)).sort_values(
        ["data", "hora", "condado", "is_business", "product_type", "is_consumption"], ignore_index=True
    )
    visto = {}

    def treinar(dados_dir):
        visto["dados"] = dados_dir
        return "m"

    def prever(m, dia):
        visto["dia"] = dia
        return prev

    monkeypatch.setitem(__import__("sys").modules, "modelo", types.SimpleNamespace(treinar=treinar, prever=prever))
    job.rodar_modelo(tmp_path, tmp_path, "2022-06-01")
    assert visto == {"dados": str(tmp_path), "dia": pd.Timestamp("2022-06-01")}
    lido = pd.read_parquet(tmp_path / "previsoes_modelo.parquet")
    assert len(lido) == len(prev)


def test_modelo_com_formato_invalido_nao_grava(tmp_path, monkeypatch):
    prev = previsoes_sinteticas(dias=1, condados=(0,)).drop(columns="erro_eur")
    monkeypatch.setitem(
        __import__("sys").modules, "modelo", types.SimpleNamespace(treinar=lambda d: 1, prever=lambda m, dia: prev)
    )
    with pytest.raises(ValueError):
        job.rodar_modelo(tmp_path, tmp_path, None)
    assert not (tmp_path / "previsoes_modelo.parquet").exists()
