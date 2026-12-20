"""Linha de base: a mesma hora `lag_horas` antes, no mesmo segmento e mesmo `is_consumption`.

Com lag >= 48 h a fonte é sempre de D-2 ou antes, o que respeita o relógio dos dados. Lag menor é
vazamento e levanta ValueError. A coluna `data_alvo_usada` vem da própria linha-fonte que entrou na
junção (não é recalculada a partir do lag), e `verificar_relogio` a confere contra D-2.
"""
from __future__ import annotations

import pandas as pd

from .janelas import LAG_MINIMO_HORAS, Janela, ultimo_alvo_disponivel
from .leitura import CHAVE


def prever_lag(alvo: pd.DataFrame, janelas: list[Janela], lag_horas: int) -> pd.DataFrame:
    """Previsão da linha de base para todos os dias das janelas.

    Devolve `CHAVE`, `datetime`, `janela`, `real_kwh`, `previsto_kwh` e `data_alvo_usada`. Linhas sem fonte
    (início da série, lacunas) ficam de fora; quem chama pode comparar com `alvo` para contar a cobertura.
    """
    if lag_horas < LAG_MINIMO_HORAS:
        raise ValueError(f"lag de {lag_horas} h < {LAG_MINIMO_HORAS} h: vazamento (alvo só vai até D-2)")
    if alvo.duplicated(CHAVE + ["datetime"]).any():
        raise ValueError("alvo com (segmento, is_consumption, datetime) duplicado: a junção duplicaria previsões")
    fonte = alvo[CHAVE + ["datetime", "target"]].copy()
    fonte["data_alvo_usada"] = fonte["datetime"].dt.normalize()  # data da linha-fonte, antes do deslocamento
    fonte["datetime"] = fonte["datetime"] + pd.Timedelta(hours=lag_horas)
    fonte = fonte.rename(columns={"target": "previsto_kwh"})
    partes = []
    for j in janelas:
        dia = alvo["datetime"].dt.normalize()
        av = alvo[(dia >= j.inicio) & (dia <= j.fim)].rename(columns={"target": "real_kwh"})
        av = av.assign(janela=j.nome)
        partes.append(av.merge(fonte, on=CHAVE + ["datetime"], how="inner"))
    saida = pd.concat(partes, ignore_index=True)
    verificar_relogio(saida)
    return saida


def verificar_relogio(previsoes: pd.DataFrame) -> None:
    """Levanta ValueError se alguma previsão do dia D usou alvo posterior a D-2."""
    limite = previsoes["datetime"].dt.normalize().map(ultimo_alvo_disponivel)
    ruins = previsoes["data_alvo_usada"] > limite
    if ruins.any():
        raise ValueError(f"{int(ruins.sum())} previsões usam alvo posterior a D-2")
