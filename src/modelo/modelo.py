"""LightGBM único para consumo e produção, com `is_consumption` como atributo (decisão 11, H22 fora do escopo).

Interface (contrato do PR-06):
- `treinar(dados_dir, ate)`: lê as bases tratadas de `dados_dir` e treina com o alvo até a data `ate` (inclusive),
  que deve ser D-2 do dia a prever. O alvo posterior a `ate` é descartado antes de qualquer cálculo.
- `prever(D)`: previsão do dia D no formato de `resultados/previsoes_baseline.parquet`, com o último modelo
  treinado (ou o `modelo` passado).

Relógio dos dados: o modelo só prevê D se `ate` <= D-2 (`ValueError` caso contrário), e `prever` recorta as bases
com `dados.disponibilidade.disponivel_para` antes de montar os atributos.

Reprodutibilidade: semente fixa e `deterministic=True` com número de threads fixo (`PARAMETROS`).
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

from dados.disponibilidade import disponivel_para
from dados.tratamento import _e_dia_de_troca
from validacao.formato import para_formato_saida
from validacao.janelas import ATRASO_ALVO_DIAS
from validacao.metricas import adicionar_erros

from . import atributos, leitura
from .atributos import BASE_GRAUS_DIA, CHAVE, SEGMENTO

SEMENTE = 42
CATEGORICAS = ["county", "product_type"]

# Perda e número de árvores escolhidos fora das janelas de avaliação (`modelo.escolher`, resultados/modelo_escolha.json).
PARAMETROS = {
    "objective": "regression",
    "learning_rate": 0.05,
    "num_leaves": 63,
    "min_child_samples": 50,
    "feature_fraction": 0.8,
    "bagging_fraction": 0.8,
    "bagging_freq": 1,
    "lambda_l2": 1.0,
    "seed": SEMENTE,
    "deterministic": True,
    "force_row_wise": True,
    "num_threads": 4,
    "verbosity": -1,
}
N_ARVORES = 600
PRIMEIRO_DIA_COM_PREVISAO = pd.Timestamp("2021-09-02")  # a rodada de D-1 mais antiga é a de 2021-09-01
_ULTIMO: "Modelo | None" = None


@dataclass
class Modelo:
    booster: lgb.Booster
    colunas: list[str]
    fim_treino: pd.Timestamp  # `ate` pedido: o limite do alvo permitido no treino
    ultimo_dia_treino: pd.Timestamp | None = None  # último dia de alvo que de fato entrou no treino
    n_treino: int = 0
    bases: dict | None = field(default=None, repr=False)  # bases lidas por `treinar`, usadas por `prever(D)`
    base_graus_dia: float = BASE_GRAUS_DIA
    parametros: dict = field(default_factory=dict)

    def importancia(self) -> pd.Series:
        return pd.Series(self.booster.feature_importance("gain"), index=self.colunas).sort_values(ascending=False)


def ajustar(X: pd.DataFrame, y: np.ndarray, parametros: dict | None = None, n_arvores: int = N_ARVORES) -> lgb.Booster:
    """Ajusta o LightGBM. Usada por `treinar` e pela avaliação em janelas (mesmo ajuste nos dois caminhos)."""
    p = {**PARAMETROS, **(parametros or {})}
    dados = lgb.Dataset(X, label=y, categorical_feature=[c for c in CATEGORICAS if c in X.columns],
                        free_raw_data=False)
    return lgb.train(p, dados, num_boost_round=n_arvores)


def treinar(dados_dir: str | Path, ate: str | pd.Timestamp, base_graus_dia: float = BASE_GRAUS_DIA,
            parametros: dict | None = None, n_arvores: int = N_ARVORES) -> Modelo:
    """Lê as bases tratadas de `dados_dir` (saída de `dados.pipeline`) e treina com o alvo até `ate`, inclusive.

    `ate` é obrigatório e deve ser D-2 do dia a prever: o alvo de `ate`+1 em diante nunca entra (é cortado
    das bases antes de montar os atributos). O modelo devolvido guarda as bases para `prever(D)`.
    """
    m = treinar_de_bases(leitura.carregar(dados_dir), ate, base_graus_dia, parametros, n_arvores)
    global _ULTIMO
    _ULTIMO = m
    return m


def treinar_de_bases(bases: dict[str, pd.DataFrame], ate: str | pd.Timestamp, base_graus_dia: float = BASE_GRAUS_DIA,
                     parametros: dict | None = None, n_arvores: int = N_ARVORES) -> Modelo:
    """Igual a `treinar`, com as bases já em memória (testes e avaliação)."""
    fim = pd.Timestamp(ate).normalize()
    alvo = bases["alvo"]
    alvo = alvo[alvo["datetime"].dt.normalize() <= fim]
    treino = alvo[alvo["datetime"].dt.normalize() >= PRIMEIRO_DIA_COM_PREVISAO]
    if treino.empty:
        raise ValueError(f"sem alvo para treinar até {fim.date()}")
    X = atributos.montar_atributos({**bases, "alvo": alvo}, treino, base_graus_dia)
    booster = ajustar(X, treino["target"].to_numpy(), parametros, n_arvores)
    return Modelo(booster=booster, colunas=list(X.columns), fim_treino=fim, base_graus_dia=base_graus_dia,
                  parametros={**PARAMETROS, **(parametros or {})}, ultimo_dia_treino=treino["datetime"].max().normalize(), n_treino=len(treino), bases=bases)


def periodo_previsivel(dados_dir: str | Path) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Primeiro e último dia D que `treinar` e `prever` aceitam com as bases tratadas de `dados_dir`.

    O primeiro tem alvo para treinar em D-2; o último tem a foto do cliente de D-2.
    """
    atraso = pd.Timedelta(days=ATRASO_ALVO_DIAS)
    alvo = leitura._ler(Path(dados_dir), "alvo", ["datetime"])["datetime"].min().normalize()
    foto = leitura._ler(Path(dados_dir), "cliente", ["date"])["date"].max()
    return max(alvo, PRIMEIRO_DIA_COM_PREVISAO) + atraso, foto + atraso


def _horas_do_dia(dia: pd.Timestamp) -> list[int]:
    """Horas do alvo no dia D: 0–23, menos as 03h dos dois dias de troca de horário (H02)."""
    return [h for h in range(24) if not (h == 3 and _e_dia_de_troca(dia))]


def grade_do_dia(bases_disponiveis: dict[str, pd.DataFrame], dia: pd.Timestamp) -> pd.DataFrame:
    """Linhas a prever em D: segmentos da foto do `cliente` de D-2 × consumo e produção × horas de D.

    Só entram os segmentos da foto de exatamente D-2, não a união de todas as fotos anteriores. Segmentos novos,
    que aparecem no alvo de D sem estar na foto, não têm como ser previstos e ficam de fora.
    """
    D2 = pd.Timestamp(dia).normalize() - pd.Timedelta(days=ATRASO_ALVO_DIAS)
    c = bases_disponiveis["cliente"]
    seg = c.loc[c["date"] == D2, SEGMENTO].drop_duplicates().reset_index(drop=True)
    if seg.empty:
        raise ValueError(f"sem foto do cliente em {D2.date()}: não há segmentos para prever {pd.Timestamp(dia).date()}")
    tipo = pd.DataFrame({"is_consumption": [0, 1]})
    horas = pd.DataFrame({"datetime": [pd.Timestamp(dia) + pd.Timedelta(hours=h) for h in _horas_do_dia(dia)]})
    g = seg.merge(tipo, how="cross").merge(horas, how="cross")
    return g[CHAVE + ["datetime"]].sort_values(CHAVE + ["datetime"], ignore_index=True)


def prever(dia: str | pd.Timestamp, modelo: Modelo | None = None,
           bases: dict[str, pd.DataFrame] | None = None) -> pd.DataFrame:
    """Previsão do dia `dia` no formato de `resultados/previsoes_baseline.parquet` (`validacao.formato`).

    Usa só o que existia às 11h de D-1. `real_kwh` vem do alvo quando ele existe nas `bases` (avaliação). Sem o
    alvo de D (produção), `real_kwh`, `erro_kwh` e `erro_eur` ficam nulos, e `validar_formato` aceita isso; o preço (`bases["precos"]`) entra só no erro em euros, nunca como atributo.
    """
    modelo = modelo or _ULTIMO
    if modelo is None:
        raise ValueError("nenhum modelo treinado: chame `treinar(dados_dir, ate)` antes de `prever(D)`")
    bases = bases if bases is not None else modelo.bases
    if bases is None:
        raise ValueError("o modelo não guarda as bases: passe `bases` a `prever`")
    D = pd.Timestamp(dia).normalize()
    limite = D - pd.Timedelta(days=ATRASO_ALVO_DIAS)
    if modelo.fim_treino > limite:
        raise ValueError(f"modelo treinado até {modelo.fim_treino.date()}: para prever {D.date()} só vale alvo até {limite.date()}")
    disp = disponivel_para(D, {k: v for k, v in bases.items() if k != "precos"})
    grade = grade_do_dia(disp, D)
    X = atributos.montar_atributos(disp, grade, modelo.base_graus_dia)[modelo.colunas]
    sem_tempo = int(X["prev_temperature"].isna().sum())
    if sem_tempo:
        warnings.warn(f"sem previsão do tempo para {sem_tempo} de {len(X)} linhas de {D.date()}: "
                      "a previsão sai sem esse dado", stacklevel=2)
    grade["previsto_kwh"] = np.clip(modelo.booster.predict(X), 0, None)
    real = bases["alvo"][CHAVE + ["datetime", "target"]].rename(columns={"target": "real_kwh"})
    saida = grade.merge(real, on=CHAVE + ["datetime"], how="left")
    saida = adicionar_erros(saida, bases["precos"] if "precos" in bases else pd.DataFrame(
        {"datetime": pd.to_datetime([]), "preco_eur_mwh": []}))
    return para_formato_saida(saida)
