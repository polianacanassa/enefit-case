"""Job, `dados.pipeline` e pacote `modelo` juntos, todos reais, sobre CSVs sintéticos (sem `data/`).

Só a linha de base é trocada: as janelas dela são de 2022 e 2023 inteiros, que os CSVs sintéticos não cobrem.
"""
import importlib.util
import sys
from pathlib import Path

import pandas as pd

from validacao.formato import validar_formato

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import job  # noqa: E402

spec = importlib.util.spec_from_file_location("csvs_sinteticos", RAIZ / "tests" / "test_dados_pipeline_sintetico.py")
sinteticos = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sinteticos)


def test_job_trata_treina_e_preve_com_o_codigo_real(tmp_path, monkeypatch):
    bruto, processado, saida = tmp_path / "bruto", tmp_path / "processado", tmp_path / "resultados"
    bruto.mkdir()
    sinteticos._escrever(bruto)
    for nome, valor in {"DADOS_DIR": bruto, "PROCESSADO_DIR": processado, "RESULTADOS_DIR": saida,
                        "DIA_D": "2022-10-31"}.items():
        monkeypatch.setenv(nome, str(valor))
    monkeypatch.setattr(job, "rodar_baseline", lambda entrada, pasta: None)

    assert job.main() == 0

    previsoes = pd.read_parquet(saida / "previsoes_modelo.parquet")
    validar_formato(previsoes)
    assert set(previsoes["data"]) == {pd.Timestamp("2022-10-31")}
    assert len(previsoes) == 2 * 24  # um segmento × consumo e produção × horas
    assert previsoes["real_kwh"].notna().all()
