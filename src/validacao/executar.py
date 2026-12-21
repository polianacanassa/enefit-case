"""Roda a validação: baseline com lag de 168 h e de 48 h, escolhe a melhor e grava os resultados.

Uso: PYTHONPATH=src python -m validacao.executar --dados data/processado --saida resultados
(`--dados` é a saída de `python -m dados.pipeline`; uma pasta com os CSV brutos (`train.csv`) ainda é aceita, com a
leitura mínima do PR-03, e dá o mesmo resultado)
"""
from __future__ import annotations

import argparse
import json
import os

import pandas as pd

from .baseline import prever_lag
from .formato import gravar, para_formato_saida
from .janelas import Janela, janelas_padrao, meses_cobertos
from .leitura import CHAVE, ler_alvo, ler_alvo_tratado, ler_precos, ler_precos_tratado
from .metricas import adicionar_erros, calcular_metricas

LAGS_HORAS = (168, 48)


def rodar(alvo: pd.DataFrame, precos: pd.DataFrame, janelas: list[Janela]) -> dict:
    """Roda as duas linhas de base. Devolve previsões e métricas de cada uma e o lag escolhido.

    A escolha usa o MAE nas linhas que as duas cobrem (para não premiar quem cobre menos), só nas primeiras
    ceil(n/2) janelas. O MAE nas janelas restantes (`mae_avaliacao`) não entra na escolha, então mostra como
    o lag escolhido se comporta fora da amostra de escolha. Com uma só janela não há como separar: escolha e
    avaliação coincidem. `janelas_vencidas` mostra, nas linhas comuns, em quantas janelas cada lag vence.
    """
    prev = {lag: adicionar_erros(prever_lag(alvo, janelas, lag), precos) for lag in LAGS_HORAS}
    comum = prev[LAGS_HORAS[0]][CHAVE + ["datetime"]]
    for lag in LAGS_HORAS[1:]:
        comum = comum.merge(prev[lag][CHAVE + ["datetime"]], on=CHAVE + ["datetime"])
    n_escolha = -(-len(janelas) // 2) if len(janelas) > 1 else len(janelas)
    nomes_escolha = [j.nome for j in janelas[:n_escolha]]
    nomes_avaliacao = [j.nome for j in janelas[n_escolha:]] or nomes_escolha
    mae_comum, mae_janela_comum, mae_escolha, mae_avaliacao = {}, {}, {}, {}
    for lag, df in prev.items():
        sub = df.merge(comum, on=CHAVE + ["datetime"])
        erro = sub["erro_kwh"].abs()
        mae_comum[lag] = float(erro.mean())
        mae_janela_comum[lag] = erro.groupby(sub["janela"]).mean()
        mae_escolha[lag] = float(erro[sub["janela"].isin(nomes_escolha)].mean())
        mae_avaliacao[lag] = float(erro[sub["janela"].isin(nomes_avaliacao)].mean())
    melhor = min(mae_escolha, key=lambda k: (mae_escolha[k], k))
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
        "janelas_escolha": nomes_escolha,
        "janelas_avaliacao": nomes_avaliacao,
        "mae_escolha": mae_escolha,
        "mae_avaliacao": mae_avaliacao,
        "n_linhas_comuns": len(comum),
        "melhor_lag_horas": melhor,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dados", default="data/processado")
    ap.add_argument("--saida", default="resultados")
    a = ap.parse_args(argv)
    janelas = janelas_padrao()
    if os.path.exists(os.path.join(a.dados, "alvo.parquet")):
        alvo, precos = ler_alvo_tratado(a.dados), ler_precos_tratado(a.dados)
    else:  # pasta de CSV brutos (leitura mínima do PR-03)
        alvo = ler_alvo(os.path.join(a.dados, "train.csv"))
        precos = ler_precos(os.path.join(a.dados, "electricity_prices.csv"))
    r = rodar(alvo, precos, janelas)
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
        "janelas_escolha": r["janelas_escolha"],
        "janelas_avaliacao": r["janelas_avaliacao"],
        "mae_kwh_escolha": {f"lag{k}h": v for k, v in r["mae_escolha"].items()},
        "mae_kwh_avaliacao": {f"lag{k}h": v for k, v in r["mae_avaliacao"].items()},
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
    print(f"escolha em {r['janelas_escolha']}: {r['mae_escolha']}; avaliação em {r['janelas_avaliacao']}: {r['mae_avaliacao']}")
    print(f"melhor: lag {melhor} h (MAE nas linhas comuns: {r['mae_linhas_comuns']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
