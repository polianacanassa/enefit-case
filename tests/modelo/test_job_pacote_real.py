"""O job (`scripts/job.py`) contra o pacote `modelo` REAL, sem módulo falso.

Os testes de `tests/app/` usam um `modelo` falso, que segue o que o job espera e não o que o pacote oferece. Aqui
o job importa, treina e prevê com o código de `src/modelo/`, sobre bases sintéticas gravadas como o
`dados.pipeline` grava. Só o tratamento e a linha de base são trocados (eles têm testes próprios).
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

from validacao.formato import validar_formato

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "scripts"))

import job  # noqa: E402

ARQUIVOS = {"alvo": "alvo", "cliente": "cliente", "historico": "historico_condado", "previsao": "previsao_condado",
            "calendario": "calendario", "neve": "neve", "precos": "precos"}


def gravar_como_o_pipeline(bases: dict[str, pd.DataFrame], pasta: Path) -> None:
    pasta.mkdir(parents=True, exist_ok=True)
    for base, arquivo in ARQUIVOS.items():
        df = bases[base]
        if base == "precos":
            df = df.rename(columns={"datetime": "datetime_local", "preco_eur_mwh": "euros_per_mwh"})
        df.to_parquet(pasta / f"{arquivo}.parquet", index=False)


@pytest.mark.parametrize("dia", ["2022-04-08", "2022-04-12"])  # com alvo (avaliação) e sem alvo (produção)
def test_job_treina_e_preve_com_o_pacote_real(tmp_path, monkeypatch, bases, dia):
    bruto, processado, saida = tmp_path / "bruto", tmp_path / "processado", tmp_path / "resultados"
    bruto.mkdir()
    (bruto / "train.csv").write_text("x")  # o job só confere que o arquivo existe antes de tratar
    D = pd.Timestamp(dia)
    ultimo = bases["alvo"]["datetime"].max().normalize()
    if D > ultimo:  # sem alvo de D: falta a rodada de D-1, copiada do último dia (a foto do cliente de D-2 já existe)
        previsao = bases["previsao"][bases["previsao"]["forecast_datetime"].dt.normalize() == ultimo].copy()
        for coluna in ("origin_datetime", "forecast_datetime"):
            previsao[coluna] += D - ultimo
        bases = {**bases, "previsao": pd.concat([bases["previsao"], previsao], ignore_index=True)}
    monkeypatch.setenv("DADOS_DIR", str(bruto))
    monkeypatch.setenv("PROCESSADO_DIR", str(processado))
    monkeypatch.setenv("RESULTADOS_DIR", str(saida))
    monkeypatch.setenv("DIA_D", dia)
    monkeypatch.setattr(job, "tratar", lambda entrada, pasta: gravar_como_o_pipeline(bases, pasta))
    monkeypatch.setattr(job, "rodar_baseline", lambda entrada, pasta: None)

    assert job.main() == 0

    import modelo

    assert Path(modelo.__file__).resolve().parent == RAIZ / "src" / "modelo"  # nada de módulo falso
    previsoes = pd.read_parquet(saida / "previsoes_modelo.parquet")
    validar_formato(previsoes)
    assert set(previsoes["data"]) == {D}
    assert len(previsoes) == 2 * 2 * 24  # segmentos × consumo/produção × horas
    assert previsoes["real_kwh"].notna().all() if D <= ultimo else previsoes["real_kwh"].isna().all()
