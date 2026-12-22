"""`DIA_D` fora do período dos dados e previsão do tempo ausente, sobre as bases sintéticas."""
import importlib.util
import sys
import warnings
from pathlib import Path

import pandas as pd
import pytest

from modelo.modelo import prever, treinar_de_bases

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "scripts"))

import job  # noqa: E402

spec = importlib.util.spec_from_file_location("gravacao_sintetica", Path(__file__).with_name("test_job_pacote_real.py"))
pacote_real = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pacote_real)


@pytest.mark.parametrize("dia", ["2022-03-02", "2022-04-13", "2023-06-01"])
def test_dia_fora_do_periodo_sai_com_mensagem_e_sem_treinar(tmp_path, monkeypatch, capsys, bases, dia):
    (tmp_path / "train.csv").write_text("x")
    monkeypatch.setenv("DADOS_DIR", str(tmp_path))
    monkeypatch.setenv("PROCESSADO_DIR", str(tmp_path / "processado"))
    monkeypatch.setenv("RESULTADOS_DIR", str(tmp_path / "resultados"))
    monkeypatch.setenv("DIA_D", dia)
    monkeypatch.setattr(job, "tratar", lambda entrada, pasta: pacote_real.gravar_como_o_pipeline(bases, pasta))
    monkeypatch.setattr(job, "rodar_baseline", lambda entrada, pasta: None)

    assert job.main() == 1

    saida = capsys.readouterr()
    assert "o modelo prevê de 2022-03-03 a 2022-04-12" in saida.err and "treinando" not in saida.out


def test_prever_avisa_quando_falta_a_previsao_do_tempo_e_so_nesse_caso(bases):
    dia = pd.Timestamp("2022-04-08")
    modelo = treinar_de_bases(bases, dia - pd.Timedelta(days=2), n_arvores=5)
    with warnings.catch_warnings():
        warnings.filterwarnings("error", message="sem previsão do tempo")
        prever(dia, modelo)
    previsao = bases["previsao"]
    sem_o_dia = {**bases, "previsao": previsao[previsao["forecast_datetime"].dt.normalize() != dia]}
    with pytest.warns(UserWarning, match="sem previsão do tempo para 96 de 96 linhas"):
        prever(dia, modelo, sem_o_dia)
