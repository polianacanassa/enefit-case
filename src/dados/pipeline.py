"""Lê data/extraido/, trata cada base e grava Parquet em data/processado/ (fora do Git).

Uso:
    PYTHONPATH=src python -m dados.pipeline --entrada data/extraido --saida data/processado

Gera: alvo, cliente, precos, gas, historico, previsao (por estação), historico_condado, previsao_condado,
calendario, neve e contagens.json (as contagens de linhas afetadas por tratamento, citadas em docs/tratamento.md).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

from . import calendario, clima, leitura, neve, tratamento

COLUNAS_HISTORICO = ["temperature", "dewpoint", "rain", "snowfall", "surface_pressure", "cloudcover_total",
                     "cloudcover_low", "cloudcover_mid", "cloudcover_high", "windspeed_10m", "winddirection_10m",
                     "shortwave_radiation", "direct_solar_radiation", "diffuse_radiation"]
COLUNAS_PREVISAO = ["temperature", "dewpoint", "cloudcover_high", "cloudcover_low", "cloudcover_mid",
                    "cloudcover_total", "10_metre_u_wind_component", "10_metre_v_wind_component",
                    "direct_solar_radiation", "surface_solar_radiation_downwards", "snowfall", "total_precipitation"]


def hash_do_codigo() -> str:
    """SHA-256 dos fontes de src/dados/: identifica com que código uma saída foi gerada (usado para detectar saída velha)."""
    h = hashlib.sha256()
    for arq in sorted(Path(__file__).parent.glob("*.py")):
        h.update(arq.name.encode() + arq.read_bytes())
    return h.hexdigest()


def processar(entrada: Path, saida: Path) -> dict:
    saida.mkdir(parents=True, exist_ok=True)
    contagens: dict[str, dict] = {"codigo": {"sha256": hash_do_codigo()}}

    def gravar(nome: str, df: pd.DataFrame) -> None:
        df.to_parquet(saida / f"{nome}.parquet", index=False)
        print(f"  {nome}.parquet: {len(df):,} linhas")

    mapa = clima.mapa_estacao_condado(leitura.ler("estacoes", entrada))
    contagens["estacoes"] = {"estacoes_mapeadas": len(mapa), "condados_com_estacao": int(mapa["county"].nunique()),
                             "condados_sem_estacao": sorted(set(clima.CONDADOS) - set(mapa["county"].astype(int)))}

    for base, funcao in (("alvo", tratamento.tratar_alvo), ("cliente", tratamento.tratar_cliente),
                         ("precos", tratamento.tratar_precos), ("gas", tratamento.tratar_gas)):
        print(f"{base}")
        df, contagens[base] = funcao(leitura.ler(base, entrada))
        gravar(base, df)

    print("historico")
    hist, contagens["historico"] = tratamento.tratar_historico(leitura.ler("historico", entrada), mapa)
    gravar("historico", hist)
    hist_c = clima.clima_por_condado(hist, ["datetime", "ocorrencia"], COLUNAS_HISTORICO, ["datetime"])
    gravar("historico_condado", hist_c)
    del hist

    print("previsao")
    prev, contagens["previsao"] = tratamento.tratar_previsao(leitura.ler("previsao", entrada), mapa)
    gravar("previsao", prev)
    prev_c = clima.clima_por_condado(prev, ["origin_datetime", "hours_ahead", "forecast_datetime"], COLUNAS_PREVISAO,
                                    ["origin_datetime", "forecast_datetime"])
    gravar("previsao_condado", prev_c)
    del prev

    print("neve e calendário")
    nv = neve.neve_acumulada(hist_c, prev_c)
    gravar("neve", nv)
    contagens["neve"] = {"linhas": len(nv), "pct_com_neve_nov_mar": round(
        100 * float(nv[nv["dia"].dt.month.isin([11, 12, 1, 2, 3])]["com_neve"].mean()), 1)}
    cal = calendario.tabela_calendario(nv["dia"].min(), nv["dia"].max())
    gravar("calendario", cal)
    contagens["calendario"] = {"dias": len(cal), "feriados": int(cal["feriado"].sum()),
                               "versao_holidays": cal["versao_holidays"].iloc[0]}

    (saida / "contagens.json").write_text(json.dumps(contagens, indent=2, ensure_ascii=False, default=str))
    return contagens


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--entrada", default="data/extraido")
    ap.add_argument("--saida", default="data/processado")
    args = ap.parse_args(argv)
    contagens = processar(Path(args.entrada), Path(args.saida))
    print(json.dumps(contagens, indent=2, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
