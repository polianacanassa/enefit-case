"""Escolha da função de perda e do número de árvores FORA das janelas de avaliação.

Treina com o alvo até 2022-01-29 e valida em 2022-02-01 a 2022-03-31, que são anteriores à primeira janela
de avaliação (2022-04-01, `validacao.janelas`). Assim os hiperparâmetros não são ajustados no que a avaliação mede.
O MAE da validação é registrado a cada 50 árvores para cada função de perda candidata.

Uso: PYTHONPATH=src python -m modelo.escolher --saida resultados/modelo_escolha.json
"""
from __future__ import annotations

import argparse
import json

import lightgbm as lgb
import numpy as np
import pandas as pd

from . import atributos, leitura
from .modelo import CATEGORICAS, PARAMETROS

FIM_TREINO = pd.Timestamp("2022-01-29")
VALIDACAO = (pd.Timestamp("2022-02-01"), pd.Timestamp("2022-03-31"))
CANDIDATAS = {"l1": "regression_l1", "l2": "regression", "huber": "huber"}
PASSO = 50
MAX_ARVORES = 800


def rodar(bases: dict[str, pd.DataFrame]) -> dict:
    alvo = bases["alvo"]
    dia = alvo["datetime"].dt.normalize()
    X = atributos.montar_atributos(bases, alvo)
    treino = ((dia <= FIM_TREINO) & (dia >= pd.Timestamp("2021-09-02"))).to_numpy()
    valid = ((dia >= VALIDACAO[0]) & (dia <= VALIDACAO[1])).to_numpy()
    y = alvo["target"].to_numpy()
    saida = {"fim_treino": str(FIM_TREINO.date()), "validacao": [str(d.date()) for d in VALIDACAO],
             "n_treino": int(treino.sum()), "n_validacao": int(valid.sum()), "mae_por_arvores": {}}
    cats = [c for c in CATEGORICAS if c in X.columns]
    for nome, objetivo in CANDIDATAS.items():
        p = {**PARAMETROS, "objective": objetivo}
        dtr = lgb.Dataset(X[treino], label=y[treino], categorical_feature=cats)
        modelo = lgb.train(p, dtr, num_boost_round=MAX_ARVORES)
        curva = {}
        for n in range(PASSO, MAX_ARVORES + 1, PASSO):
            pred = np.clip(modelo.predict(X[valid], num_iteration=n), 0, None)
            curva[n] = float(np.mean(np.abs(pred - y[valid])))
        saida["mae_por_arvores"][nome] = curva
        print(nome, {k: round(v, 2) for k, v in curva.items()}, flush=True)
    # baseline com lag de 168 h nas mesmas linhas de validação, como referência
    ref = X.loc[valid, "lag_168h"].to_numpy()
    ok = ~np.isnan(ref)
    saida["mae_referencia_lag168h"] = float(np.mean(np.abs(ref[ok] - y[valid][ok])))
    saida["melhor"] = min(((n, k, v) for n, c in saida["mae_por_arvores"].items() for k, v in c.items()),
                          key=lambda t: t[2])[:2]
    return saida


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dados", default="data/processado")
    ap.add_argument("--saida", default="resultados/modelo_escolha.json")
    a = ap.parse_args(argv)
    r = rodar(leitura.carregar(a.dados))
    with open(a.saida, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print("melhor (perda, árvores):", r["melhor"], "referência lag168h:", r["mae_referencia_lag168h"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
