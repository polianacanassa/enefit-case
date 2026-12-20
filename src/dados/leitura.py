"""Leitura dos CSV de data/extraido/. Só lê e tipa; nenhum tratamento acontece aqui."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ARQUIVOS = {
    "alvo": "train.csv",
    "cliente": "client.csv",
    "precos": "electricity_prices.csv",
    "gas": "gas_prices.csv",
    "historico": "historical_weather.csv",
    "previsao": "forecast_weather.csv",
    "estacoes": "weather_station_to_county_mapping.csv",
}

_DATAS = {
    "alvo": ["datetime"],
    "cliente": ["date"],
    "precos": ["forecast_date", "origin_date"],
    "gas": ["forecast_date", "origin_date"],
    "historico": ["datetime"],
    "previsao": ["origin_datetime", "forecast_datetime"],
    "estacoes": [],
}


def ler(base: str, pasta: str | Path) -> pd.DataFrame:
    """Lê uma base (chave de ARQUIVOS) de `pasta` com as colunas de data já como datetime."""
    caminho = Path(pasta) / ARQUIVOS[base]
    if not caminho.exists():
        raise FileNotFoundError(f"{caminho} não existe; rode scripts/baixar_dados.sh")
    return pd.read_csv(caminho, parse_dates=_DATAS[base])


def ler_todas(pasta: str | Path) -> dict[str, pd.DataFrame]:
    return {base: ler(base, pasta) for base in ARQUIVOS}
