"""Modelo de consumo e produção (PR-04): LightGBM único com `is_consumption` como atributo.

Contrato usado por `scripts/job.py`: `treinar(dados_dir, ate)`, com `dados_dir` igual à saída de `dados.pipeline`
(Parquet tratados), e depois `prever(D, modelo)`.
"""
from .modelo import prever, treinar

__all__ = ["prever", "treinar"]
