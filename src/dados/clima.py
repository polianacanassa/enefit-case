"""Clima por condado: mapeamento estação → condado e média por condado e hora.

Decisões: H03 (fica o mapeamento por condado, sem vizinhos nem média nacional como atributo extra) e H01
(o mapeamento usa coordenadas arredondadas a 0,1°, porque o arquivo traz valores como 58,49999).
O condado 12 (UNKNOWN) não tem estação no mapeamento: recebe a média nacional das 112 estações, marcada em
`media_nacional`. Fontes dessa regra (resumos, não citações literais): o desenho do teste da H03 (`hipoteses/resultados/H03-cobertura-espacial-clima.md`,
linhas 9 e 23) e a H04 (`hipoteses/resultados/H04-neve-paineis.md`), que usam a média nacional para o condado 12. A decisão 7 ("sem média nacional")
recusa a média nacional como atributo ADICIONAL de todos os condados (versão C da H03), não o preenchimento do 12.
Estações sem condado (63 de 112) não entram na média de nenhum condado.
"""
from __future__ import annotations

import pandas as pd

CASAS = 1  # casas decimais do arredondamento das coordenadas
CONDADO_SEM_ESTACAO = 12
CONDADOS = tuple(range(16))


def juntar(esq: pd.DataFrame, dir_: pd.DataFrame, chave: list[str], como: str = "left") -> pd.DataFrame:
    """Junção muitos-para-um que falha se a chave da direita repetir ou se o número de linhas mudar."""
    n = len(esq)
    saida = esq.merge(dir_, on=chave, how=como, validate="m:1")
    if len(saida) != n:
        raise ValueError(f"a junção por {chave} mudou o número de linhas: {n} -> {len(saida)}")
    return saida


def arredondar_coordenadas(df: pd.DataFrame) -> pd.DataFrame:
    """Acrescenta `la` e `lo` (latitude e longitude arredondadas a 0,1°)."""
    saida = df.copy()
    saida["la"] = saida["latitude"].round(CASAS)
    saida["lo"] = saida["longitude"].round(CASAS)
    return saida


def mapa_estacao_condado(estacoes: pd.DataFrame) -> pd.DataFrame:
    """Tabela (la, lo, county) só das estações mapeadas, com a chave arredondada e única."""
    mp = arredondar_coordenadas(estacoes)
    mapeadas = mp.dropna(subset=["county"])[["la", "lo", "county"]].copy()
    mapeadas["county"] = mapeadas["county"].astype("int8")
    if mapeadas.duplicated(["la", "lo"]).any():
        raise ValueError("duas linhas do mapeamento caem na mesma coordenada arredondada")
    return mapeadas.reset_index(drop=True)


def anexar_condado(df: pd.DataFrame, mapa: pd.DataFrame) -> pd.DataFrame:
    """Acrescenta `la`, `lo` e `county` (nulo nas estações sem condado), sem mudar o número de linhas."""
    base = arredondar_coordenadas(df)
    return juntar(base, mapa, ["la", "lo"], como="left")


def clima_por_condado(df: pd.DataFrame, chave_tempo: list[str], colunas: list[str],
                      chave_hora_local: list[str]) -> pd.DataFrame:
    """Média por condado e instante, com o condado 12 (sem estação) preenchido pela média nacional.

    `df` precisa ter `county` (de `anexar_condado`). A média nacional usa todas as estações, mapeadas ou não.
    `chave_hora_local` são as colunas que identificam a hora local (sem a ocorrência): o condado e essas colunas que
    aparecem em mais de uma linha marcam a hora repetida do outono em `hora_repetida`. Para juntar com o alvo por
    hora local, use só `hora_repetida` = False. Isso vale para junções na mesma hora: nos lags de 48 h e 168 h do
    PR-04 a hora repetida deixa 264 linhas do alvo sem par ou duplicadas (docs/tratamento.md).
    Saída: county, <chave_tempo>, <colunas>, n_estacoes, media_nacional, hora_repetida.
    """
    mapeado = df.dropna(subset=["county"])
    g = mapeado.groupby(["county", *chave_tempo], observed=True)
    por_condado = g[colunas].mean()
    por_condado["n_estacoes"] = g.size()
    por_condado = por_condado.reset_index()
    por_condado["media_nacional"] = False

    nacional = df.groupby(chave_tempo)[colunas].mean().reset_index()
    nacional["n_estacoes"] = df.groupby(chave_tempo).size().to_numpy()
    nacional["media_nacional"] = True
    presentes = set(por_condado["county"].astype(int))
    extras = [nacional.assign(county=c) for c in CONDADOS if c not in presentes]
    saida = pd.concat([por_condado, *extras], ignore_index=True)
    saida["county"] = saida["county"].astype("int8")
    saida["hora_repetida"] = saida.groupby(["county", *chave_hora_local])["n_estacoes"].transform("size") > 1
    return saida[["county", *chave_tempo, *colunas, "n_estacoes", "media_nacional", "hora_repetida"]]
