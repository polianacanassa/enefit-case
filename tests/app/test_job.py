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
    monkeypatch.setattr(job, "RAIZ", tmp_path)
    alvo = tmp_path / "data" / "extraido"
    comandos = []
    monkeypatch.setattr(subprocess, "run", lambda cmd, check: comandos.append(cmd))
    with pytest.raises(job.ErroJob, match="train.csv"):
        job.baixar(alvo)
    assert comandos[0][0] == "bash" and comandos[0][1].endswith("scripts/baixar_dados.sh")


def test_falha_do_download_vira_erro_claro_e_codigo_1(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(job, "RAIZ", tmp_path)

    def falha(cmd, check):
        raise subprocess.CalledProcessError(1, cmd)

    monkeypatch.setattr(subprocess, "run", falha)
    monkeypatch.setenv("DADOS_DIR", str(tmp_path / "data" / "extraido"))
    monkeypatch.setenv("RESULTADOS_DIR", str(tmp_path / "res"))
    assert job.main() == 1
    assert "[job] ERRO" in capsys.readouterr().err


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

    def treinar(dados_dir, ate):
        visto["dados"] = dados_dir
        visto["ate"] = ate
        return "m"

    def prever(m, dia):
        visto["dia"] = dia
        return prev

    monkeypatch.setitem(__import__("sys").modules, "modelo", types.SimpleNamespace(treinar=treinar, prever=prever))
    job.rodar_modelo(tmp_path, tmp_path, "2022-06-01")
    assert visto == {"dados": str(tmp_path), "ate": pd.Timestamp("2022-05-30"), "dia": pd.Timestamp("2022-06-01")}
    lido = pd.read_parquet(tmp_path / "previsoes_modelo.parquet")
    assert len(lido) == len(prev)


def test_modelo_com_formato_invalido_nao_grava(tmp_path, monkeypatch):
    prev = previsoes_sinteticas(dias=1, condados=(0,)).drop(columns="erro_eur")
    monkeypatch.setitem(
        __import__("sys").modules, "modelo", types.SimpleNamespace(treinar=lambda d, ate: 1, prever=lambda m, dia: prev)
    )
    with pytest.raises(ValueError):
        job.rodar_modelo(tmp_path, tmp_path, "2022-06-01")
    assert not (tmp_path / "previsoes_modelo.parquet").exists()


# ---- regressão da revisão da verificação do PR-06 ----


def _ambiente(monkeypatch, tmp_path, **env):
    monkeypatch.setenv("DADOS_DIR", str(tmp_path / "dados"))
    monkeypatch.setenv("RESULTADOS_DIR", str(tmp_path / "res"))
    monkeypatch.setenv("PROCESSADO_DIR", str(tmp_path / "proc"))
    (tmp_path / "dados").mkdir(exist_ok=True)
    (tmp_path / "dados" / "train.csv").write_text("x")
    monkeypatch.delenv("DIA_D", raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)


@pytest.mark.parametrize("dia,ate", [("2022-06-10", "2022-06-08"), ("2023-03-01", "2023-02-27"), ("2022-01-01", "2021-12-30")])
def test_regressao_1_modelo_treina_so_ate_d_menos_2(tmp_path, monkeypatch, dia, ate):
    """Achado 1 (alto): o corte do treino é D-2 e é calculado pelo job, não pelo modelo."""
    prev = previsoes_sinteticas(dias=1, condados=(0,)).sort_values(
        ["data", "hora", "condado", "is_business", "product_type", "is_consumption"], ignore_index=True
    )
    corte = {}
    monkeypatch.setitem(
        __import__("sys").modules,
        "modelo",
        types.SimpleNamespace(treinar=lambda d, a: corte.setdefault("ate", a), prever=lambda m, d: prev),
    )
    job.rodar_modelo(tmp_path, tmp_path, dia)
    assert corte["ate"] == pd.Timestamp(ate)
    assert corte["ate"] <= pd.Timestamp(dia) - pd.Timedelta(days=2)


def test_regressao_1_sem_dia_d_o_modelo_nao_roda(tmp_path, monkeypatch):
    _ambiente(monkeypatch, tmp_path)
    chamadas = []
    monkeypatch.setattr(job, "tratar", lambda d, p: None)
    monkeypatch.setattr(job, "rodar_baseline", lambda d, s: chamadas.append("baseline"))
    monkeypatch.setattr(job, "rodar_modelo", lambda d, s, dia: chamadas.append("modelo"))
    monkeypatch.setattr(job, "modulo_existe", lambda n: True)
    assert job.main() == 0
    assert chamadas == ["baseline"]


def test_regressao_1_com_dia_d_o_modelo_roda_depois_da_baseline(tmp_path, monkeypatch):
    _ambiente(monkeypatch, tmp_path, DIA_D="2022-06-10")
    chamadas = []
    monkeypatch.setattr(job, "tratar", lambda d, p: chamadas.append("tratar"))
    monkeypatch.setattr(job, "rodar_baseline", lambda d, s: chamadas.append("baseline"))
    monkeypatch.setattr(job, "rodar_modelo", lambda d, s, dia: chamadas.append(("modelo", dia)))
    monkeypatch.setattr(job, "modulo_existe", lambda n: True)
    assert job.main() == 0
    assert chamadas == ["tratar", "baseline", ("modelo", "2022-06-10")]


def test_regressao_1_dia_d_invalido_da_erro_claro(tmp_path, monkeypatch, capsys):
    _ambiente(monkeypatch, tmp_path, DIA_D="ontem")
    monkeypatch.setattr(job, "tratar", lambda d, p: None)
    monkeypatch.setattr(job, "rodar_baseline", lambda d, s: None)
    monkeypatch.setattr(job, "modulo_existe", lambda n: True)
    assert job.main() == 1
    assert "DIA_D inválido" in capsys.readouterr().err


def test_regressao_2_o_job_roda_o_pipeline_de_dados_e_nao_so_checa(tmp_path, monkeypatch):
    chamadas = []

    def fake_run(cmd, env=None, **kw):
        chamadas.append((cmd, env))
        return types.SimpleNamespace(returncode=0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    job.tratar(tmp_path / "ext", tmp_path / "proc")
    cmd, env = chamadas[0]
    assert cmd[1:3] == ["-m", "dados.pipeline"]
    assert cmd[cmd.index("--entrada") + 1] == str(tmp_path / "ext")
    assert cmd[cmd.index("--saida") + 1] == str(tmp_path / "proc")
    assert env["PYTHONPATH"].endswith("src")


def test_regressao_2_o_pipeline_roda_antes_da_baseline(tmp_path, monkeypatch):
    _ambiente(monkeypatch, tmp_path)
    ordem = []
    monkeypatch.setattr(job, "modulo_existe", lambda n: n == "dados")
    monkeypatch.setattr(job, "tratar", lambda d, p: ordem.append("tratar"))
    monkeypatch.setattr(job, "rodar_baseline", lambda d, s: ordem.append("baseline"))
    assert job.main() == 0 and ordem == ["tratar", "baseline"]


def test_regressao_2_falha_do_pipeline_para_o_job_com_mensagem(tmp_path, monkeypatch, capsys):
    _ambiente(monkeypatch, tmp_path)
    chamadas = []
    monkeypatch.setattr(job, "modulo_existe", lambda n: n == "dados")
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: types.SimpleNamespace(returncode=3))
    monkeypatch.setattr(job, "rodar_baseline", lambda d, s: chamadas.append("baseline"))
    assert job.main() == 1 and chamadas == []
    assert "dados.pipeline" in capsys.readouterr().err


def test_regressao_4_sem_token_a_mensagem_pede_o_token_e_nao_ha_traceback(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("KAGGLE_API_TOKEN", raising=False)
    monkeypatch.setattr(job, "RAIZ", tmp_path)

    def falha(cmd, check):
        raise subprocess.CalledProcessError(22, cmd)

    monkeypatch.setattr(subprocess, "run", falha)
    monkeypatch.setenv("DADOS_DIR", str(tmp_path / "data" / "extraido"))
    monkeypatch.setenv("RESULTADOS_DIR", str(tmp_path / "res"))
    assert job.main() == 1
    err = capsys.readouterr().err
    assert "KAGGLE_API_TOKEN" in err and ".env.example" in err
    assert "Traceback" not in err and "CalledProcessError" not in err


def test_regressao_4_com_token_invalido_a_mensagem_e_outra(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("KAGGLE_API_TOKEN", "x")
    monkeypatch.setattr(job, "RAIZ", tmp_path)

    def falha(cmd, check):
        raise subprocess.CalledProcessError(22, cmd)

    monkeypatch.setattr(subprocess, "run", falha)
    monkeypatch.setenv("DADOS_DIR", str(tmp_path / "data" / "extraido"))
    monkeypatch.setenv("RESULTADOS_DIR", str(tmp_path / "res"))
    assert job.main() == 1
    err = capsys.readouterr().err
    assert "mesmo com KAGGLE_API_TOKEN" in err and "Traceback" not in err
