"""Leitura das bases tratadas por `src/dados/` (saída de `python -m dados.pipeline`, em `data/processado/`).

O modelo não lê os CSV brutos: tudo vem das tabelas já tratadas (H01, H02, H13, H27, decisões 3, 7, 9, 10, 15).
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from dados import clima

PASTA_PADRAO = Path("data/processado")

COLUNAS_ALVO = ["county", "is_business", "product_type", "is_consumption", "datetime", "target"]
COLUNAS_HISTORICO_CONDADO = [
    "county", "datetime", "temperature", "shortwave_radiation", "cloudcover_total", "hora_repetida",
]


def _ler(pasta: Path, nome: str, colunas: list[str] | None = None) -> pd.DataFrame:
    caminho = Path(pasta) / f"{nome}.parquet"
    if not caminho.exists():
        raise FileNotFoundError(f"{caminho} não existe; rode `PYTHONPATH=src python -m dados.pipeline`")
    return pd.read_parquet(caminho, columns=colunas)


def carregar(pasta: str | Path = PASTA_PADRAO) -> dict[str, pd.DataFrame]:
    """Bases do modelo, com as chaves usadas por `atributos.montar_atributos` e `dados.disponibilidade`.

    `historico` e `previsao` são as tabelas por condado. `precos` não é base de atributos: só a avaliação a usa.
    """
    pasta = Path(pasta)
    return {
        "alvo": _ler(pasta, "alvo", COLUNAS_ALVO),
        "cliente": _ler(pasta, "cliente"),
        "historico": _ler(pasta, "historico_condado", COLUNAS_HISTORICO_CONDADO),
        "previsao": _ler(pasta, "previsao_condado"),
        "calendario": _ler(pasta, "calendario"),
        "neve": _ler(pasta, "neve"),
        "precos": precos_para_avaliacao(_ler(pasta, "precos")),
    }


def precos_para_avaliacao(precos: pd.DataFrame) -> pd.DataFrame:
    """Preço do dia seguinte (€/MWh) por hora local, com o alinhamento da H27. Só para a avaliação."""
    return precos.rename(columns={"datetime_local": "datetime", "euros_per_mwh": "preco_eur_mwh"})[
        ["datetime", "preco_eur_mwh"]
    ]


def historico_sem_correcao_de_fuso(pasta: str | Path = PASTA_PADRAO) -> pd.DataFrame:
    """Histórico por condado com o RÓTULO da hora usado como se fosse a hora local (sem a decisão 1, H01).

    É a alternativa A da decisão 1: o `datetime` passa a ser o rótulo bruto (UTC+3 fixo) e as médias por
    condado são refeitas. Serve só para a comparação com e sem correção de fuso.
    """
    h = _ler(Path(pasta), "historico", ["county", "datetime_rotulo", "temperature", "shortwave_radiation",
                                      "cloudcover_total"])
    h = h.rename(columns={"datetime_rotulo": "datetime"})
    saida = clima.clima_por_condado(h, ["datetime"], ["temperature", "shortwave_radiation", "cloudcover_total"],
                                    ["datetime"])
    return saida[COLUNAS_HISTORICO_CONDADO]
