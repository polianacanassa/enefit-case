"""Modelo de consumo e produção (PR-04): LightGBM único com `is_consumption` como atributo.

Contrato usado por `scripts/job.py`: `treinar(dados_dir, ate)`, com `dados_dir` igual à saída de `dados.pipeline`
(Parquet tratados), e depois `prever(D, modelo)`.
`periodo_previsivel(dados_dir)` diz quais dias D os dados permitem.
"""
from .modelo import periodo_previsivel, prever, treinar

__all__ = ["periodo_previsivel", "prever", "treinar"]
