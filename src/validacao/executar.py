"""Roda a validação: baseline com lag de 168 h e de 48 h, escolhe a melhor e grava os resultados.

Uso: PYTHONPATH=src python -m validacao.executar --dados data/extraido --saida resultados
"""
from __future__ import annotations

import argparse
import json
import os

import pandas as pd

from .baseline import prever_lag
from .formato import gravar, para_formato_saida
from .janelas import Janela, janelas_padrao, meses_cobertos
from .leitura import CHAVE, ler_alvo, ler_precos
from .metricas import adicionar_erros, calcular_metricas

LAGS_HORAS = (168, 48)


def rodar(alvo: pd.DataFrame, precos: pd.DataFrame, janelas: list[Janela]) -> dict:
    """Roda as duas linhas de base. Devolve previsões e métricas de cada uma e o lag escolhido.

    A escolha usa o MAE geral nas linhas que as duas cobrem, para não premiar quem cobre menos.
    Escolha e avaliação usam as mesmas janelas; com só dois candidatos isso é aceitável, e por isso
    `janelas_vencidas` mostra, nas mesmas linhas comuns da escolha, em quantas janelas cada lag vence. O PR-04, com mais
    candidatos, deve separar a escolha da avaliação.
    """
    prev = {lag: adicionar_erros(prever_lag(alvo, janelas, lag), precos) for lag in LAGS_HORAS}
    comum = prev[LAGS_HORAS[0]][CHAVE + ["datetime"]]
    for lag in LAGS_HORAS[1:]:
        comum = comum.merge(prev[lag][CHAVE + ["datetime"]], on=CHAVE + ["datetime"])
    mae_comum, mae_janela_comum = {}, {}
    for lag, df in prev.items():
        sub = df.merge(comum, on=CHAVE + ["datetime"])
        mae_comum[lag] = float(sub["erro_kwh"].abs().mean())
        mae_janela_comum[lag] = sub["erro_kwh"].abs().groupby(sub["janela"]).mean()
    melhor = min(mae_comum, key=lambda k: (mae_comum[k], k))
    metricas = {lag: calcular_metricas(df) for lag, df in prev.items()}
    dia = alvo["datetime"].dt.normalize()
    n_alvo = int(sum(((dia >= j.inicio) & (dia <= j.fim)).sum() for j in janelas))
    # mesma base da escolha: MAE por janela nas linhas comuns às duas linhas de base
    vencidas = {
        lag: int(sum(mae_janela_comum[lag][j.nome] < min(mae_janela_comum[o][j.nome] for o in prev if o != lag) for j in janelas))
        for lag in prev
    }
    return {
        "n_alvo_nas_janelas": n_alvo,
        "cobertura": {lag: {"n_previstas": len(df), "n_sem_previsao": n_alvo - len(df)} for lag, df in prev.items()},
        "janelas_vencidas": vencidas,
        "previsoes": prev,
        "metricas": metricas,
        "mae_linhas_comuns": mae_comum,
        "n_linhas_comuns": len(comum),
        "melhor_lag_horas": melhor,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dados", default="data/extraido")
    ap.add_argument("--saida", default="resultados")
    a = ap.parse_args(argv)
    janelas = janelas_padrao()
    r = rodar(ler_alvo(os.path.join(a.dados, "train.csv")), ler_precos(os.path.join(a.dados, "electricity_prices.csv")), janelas)
    melhor = r["melhor_lag_horas"]
    gravar(para_formato_saida(r["previsoes"][melhor]), os.path.join(a.saida, "previsoes_baseline.parquet"))
    resumo = {
        "janelas": [{"nome": j.nome, "inicio": str(j.inicio.date()), "fim": str(j.fim.date())} for j in janelas],
        "meses_cobertos": sorted(meses_cobertos(janelas)),
        "mae_kwh_nas_linhas_comuns": {f"lag{k}h": v for k, v in r["mae_linhas_comuns"].items()},
        "n_linhas_comuns": r["n_linhas_comuns"],
        "n_alvo_nas_janelas": r["n_alvo_nas_janelas"],
        "cobertura": {f"lag{k}h": v for k, v in r["cobertura"].items()},
        "janelas_vencidas": {f"lag{k}h": v for k, v in r["janelas_vencidas"].items()},
        "melhor_lag_horas": melhor,
        "metricas": {
            f"lag{lag}h": {k: json.loads(v.to_json(orient="records")) for k, v in m.items()}
            for lag, m in r["metricas"].items()
        },
    }
    with open(os.path.join(a.saida, "baseline_metricas.json"), "w", encoding="utf-8") as f:
        json.dump(resumo, f, ensure_ascii=False, indent=2)
    for lag, m in r["metricas"].items():
        g = m["geral"].iloc[0]
        print(f"lag {lag:>3} h: n={int(g.n)} MAE={g.mae_kwh:.3f} kWh erro médio={g.erro_eur_medio:.4f} €")
    print(f"alvo nas janelas: {r['n_alvo_nas_janelas']}; cobertura: {r['cobertura']}; janelas vencidas: {r['janelas_vencidas']}")
    print(f"melhor: lag {melhor} h (MAE nas linhas comuns: {r['mae_linhas_comuns']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
