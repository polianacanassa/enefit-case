"""Avaliação do modelo nas mesmas janelas crescentes da linha de base (PR-03), em kWh e em euros.

Para cada janela o modelo é treinado só com o alvo até o D-2 do primeiro dia da janela (`Janela.fim_treino`) e
prevê todos os dias dela; os lags dos atributos usam o alvo real já disponível (D-2 ou antes). Compara:

- o modelo com a linha de base de lag 168 h (a escolhida no PR-03), nas linhas que as duas cobrem;
- com e sem a correção de fuso do histórico (H01, decisão 1), com uma segunda semente para medir o ruído do ajuste;
- graus-dia com base 15 °C contra 10 °C (H24, decisão 12).

Uso: PYTHONPATH=src python -m modelo.avaliar --dados data/processado --saida resultados
"""
from __future__ import annotations

import argparse
import json
import os

import numpy as np
import pandas as pd

from validacao.baseline import prever_lag
from validacao.formato import gravar, para_formato_saida
from validacao.janelas import Janela, janelas_padrao
from validacao.metricas import PRECO_PICO_EUR_MWH, adicionar_erros, calcular_metricas

from . import atributos, leitura
from .atributos import BASE_GRAUS_DIA, CHAVE
from .modelo import N_ARVORES, PARAMETROS, PRIMEIRO_DIA_COM_PREVISAO, ajustar

LAG_BASELINE_HORAS = 168  # a linha de base escolhida no PR-03 (resultados/baseline_metricas.json)


def estacao_do_ano(mes: pd.Series) -> pd.Series:
    """Estação meteorológica no hemisfério norte: inverno dez–fev, primavera mar–mai, verão jun–ago, outono set–nov."""
    nomes = {12: "inverno", 1: "inverno", 2: "inverno", 3: "primavera", 4: "primavera", 5: "primavera",
             6: "verao", 7: "verao", 8: "verao", 9: "outono", 10: "outono", 11: "outono"}
    return mes.map(nomes)


def avaliar_variante(bases: dict[str, pd.DataFrame], janelas: list[Janela], *, historico: pd.DataFrame | None = None,
                     base_graus_dia: float = BASE_GRAUS_DIA, parametros: dict | None = None,
                     n_arvores: int = N_ARVORES) -> pd.DataFrame:
    """Previsões do modelo em todas as janelas (uma linha por linha do alvo dentro delas), com erros e preço."""
    b = dict(bases)
    if historico is not None:
        b["historico"] = historico
    alvo = b["alvo"].reset_index(drop=True)
    X = atributos.montar_atributos(b, alvo, base_graus_dia)
    dia = alvo["datetime"].dt.normalize()
    y = alvo["target"].to_numpy()
    partes = []
    for j in janelas:
        treino = ((dia <= j.fim_treino()) & (dia >= PRIMEIRO_DIA_COM_PREVISAO)).to_numpy()
        aval = ((dia >= j.inicio) & (dia <= j.fim)).to_numpy()
        booster = ajustar(X[treino], y[treino], parametros, n_arvores)
        p = alvo.loc[aval, CHAVE + ["datetime", "target"]].rename(columns={"target": "real_kwh"})
        p["previsto_kwh"] = np.clip(booster.predict(X[aval]), 0, None)
        p["janela"] = j.nome
        partes.append(p)
        print(f"  {j.nome}: treino {int(treino.sum()):,} linhas, previsão {int(aval.sum()):,}", flush=True)
    return adicionar_erros(pd.concat(partes, ignore_index=True), b["precos"])


def resumo(df: pd.DataFrame) -> dict:
    """MAE e euros de um conjunto de linhas (mesmos agregados de `validacao.metricas`)."""
    sem_pico = df.loc[df["preco_eur_mwh"] < PRECO_PICO_EUR_MWH, "erro_eur"].sum()
    return {"n": int(len(df)), "mae_kwh": float(df["erro_kwh"].abs().mean()),
            "erro_eur_medio": float(df["erro_eur"].mean()), "erro_eur_total": float(df["erro_eur"].sum()),
            "erro_eur_total_sem_pico": float(sem_pico), "n_sem_preco": int(df["erro_eur"].isna().sum())}


def tabelas(df: pd.DataFrame) -> dict:
    d = df.assign(estacao=estacao_do_ano(df["datetime"].dt.month))
    return {
        "geral": resumo(d),
        "por_is_consumption": {int(k): resumo(g) for k, g in d.groupby("is_consumption")},
        "por_estacao": {k: resumo(g) for k, g in d.groupby("estacao")},
        "por_estacao_e_is_consumption": {f"{k[0]}|{int(k[1])}": resumo(g)
                                         for k, g in d.groupby(["estacao", "is_consumption"])},
        "por_janela": {k: resumo(g) for k, g in d.groupby("janela")},
    }


def comparar_com_baseline(modelo: pd.DataFrame, baseline: pd.DataFrame) -> dict:
    """Modelo e linha de base nas MESMAS linhas (as que a linha de base cobre)."""
    chave = CHAVE + ["datetime"]
    m = modelo.merge(baseline[chave + ["previsto_kwh"]].rename(columns={"previsto_kwh": "previsto_base"}),
                     on=chave, how="inner")
    base = m.assign(previsto_kwh=m["previsto_base"], erro_kwh=m["previsto_base"] - m["real_kwh"])
    base["erro_eur"] = base["erro_kwh"].abs() * base["preco_eur_mwh"] / 1000
    return {"n_linhas_comuns": int(len(m)), "modelo": tabelas(m), "baseline": tabelas(base),
            "n_linhas_modelo_sem_baseline": int(len(modelo) - len(m))}


def diferenca_diaria(a: pd.DataFrame, b: pd.DataFrame, n_boot: int = 2000, semente: int = 42) -> dict:
    """MAE de `a` menos MAE de `b` por dia (linhas comuns), com intervalo de 95% por bootstrap dos dias."""
    chave = CHAVE + ["datetime"]
    m = a[chave + ["erro_kwh"]].merge(b[chave + ["erro_kwh"]], on=chave, suffixes=("_a", "_b"))
    dia = m["datetime"].dt.normalize()
    d = (m["erro_kwh_a"].abs() - m["erro_kwh_b"].abs()).groupby(dia).mean().to_numpy()
    rng = np.random.default_rng(semente)
    medias = rng.choice(d, size=(n_boot, len(d)), replace=True).mean(axis=1)
    return {"n_dias": int(len(d)), "diferenca_media_mae_kwh": float(d.mean()),
            "ic95": [float(np.percentile(medias, 2.5)), float(np.percentile(medias, 97.5))],
            "dias_em_que_a_ganha": int((d < 0).sum())}


def importancia_do_modelo_final(dados: str, saida: str) -> dict:
    """Importância por ganho de um modelo treinado com todo o alvo até D-2 do último dia (2023-05-29)."""
    from .modelo import treinar

    m = treinar(dados, ate="2023-05-29")
    imp = m.importancia()
    r = {"treinado_ate": str(m.ultimo_dia_treino.date()), "n_treino": m.n_treino,
         "ganho_relativo": {k: float(v) for k, v in (imp / imp.sum()).items()}}
    with open(os.path.join(saida, "modelo_importancia.json"), "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    return r


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dados", default="data/processado")
    ap.add_argument("--saida", default="resultados")
    ap.add_argument("--importancia", action="store_true", help="só treina o modelo final e grava a importância")
    ap.add_argument("--sem-extras", action="store_true", help="só o modelo principal e a comparação da H01")
    a = ap.parse_args(argv)
    if a.importancia:
        r = importancia_do_modelo_final(a.dados, a.saida)
        print({k: round(v, 3) for k, v in list(r["ganho_relativo"].items())[:15]})
        return 0
    janelas = janelas_padrao()
    bases = leitura.carregar(a.dados)
    baseline = pd.read_parquet(os.path.join(a.saida, "previsoes_baseline.parquet"))
    baseline = baseline.rename(columns={"data": "d", "condado": "county"})
    baseline["datetime"] = baseline["d"] + pd.to_timedelta(baseline["hora"], unit="h")
    sem_fuso = leitura.historico_sem_correcao_de_fuso(a.dados)

    variantes: dict[str, dict] = {"com_correcao_fuso": {}, "sem_correcao_fuso": {"historico": sem_fuso}}
    if not a.sem_extras:
        variantes["com_correcao_fuso_semente_43"] = {"parametros": {"seed": 43}}
        variantes["graus_dia_base_10"] = {"base_graus_dia": 10.0}
    previsoes = {}
    for nome, kw in variantes.items():
        print(nome, flush=True)
        previsoes[nome] = avaliar_variante(bases, janelas, **kw)

    principal = previsoes["com_correcao_fuso"]
    gravar(para_formato_saida(principal), os.path.join(a.saida, "previsoes_modelo.parquet"))
    resultado = {
        "janelas": [{"nome": j.nome, "inicio": str(j.inicio.date()), "fim": str(j.fim.date())} for j in janelas],
        "parametros": {k: v for k, v in PARAMETROS.items()},
        "lag_baseline_horas": LAG_BASELINE_HORAS,
        "modelo_principal": tabelas(principal),
        "contra_baseline": comparar_com_baseline(principal, baseline),
        "variantes": {n: tabelas(p) for n, p in previsoes.items()},
        "h01_com_contra_sem_correcao": diferenca_diaria(previsoes["com_correcao_fuso"], previsoes["sem_correcao_fuso"]),
    }
    if not a.sem_extras:
        resultado["ruido_da_semente"] = diferenca_diaria(previsoes["com_correcao_fuso"],
                                                         previsoes["com_correcao_fuso_semente_43"])
        resultado["graus_dia_base_15_contra_10"] = diferenca_diaria(previsoes["com_correcao_fuso"],
                                                                    previsoes["graus_dia_base_10"])
    # H01 também só no inverno, que é onde a correção desloca as horas
    inverno = {n: p[estacao_do_ano(p["datetime"].dt.month) == "inverno"] for n, p in previsoes.items()}
    resultado["h01_so_inverno"] = diferenca_diaria(inverno["com_correcao_fuso"], inverno["sem_correcao_fuso"])
    with open(os.path.join(a.saida, "modelo_metricas.json"), "w", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=2)
    g = resultado["contra_baseline"]
    print("linhas comuns:", g["n_linhas_comuns"], "| MAE modelo", g["modelo"]["geral"]["mae_kwh"],
          "| MAE baseline", g["baseline"]["geral"]["mae_kwh"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
