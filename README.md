# Case Enefit — previsão de consumo e geração de prosumidores

Case técnico para a vaga de Cientista de Dados Sênior na Soul Technology, a partir da competição
"Enefit – Predict Energy Behavior of Prosumers" (Kaggle).

Status: em construção.

## Dados
Os dados não estão neste repositório: as regras da competição proíbem redistribuí-los.
Baixe pela página da competição no Kaggle e coloque os arquivos em `data/`,
ou rode `scripts/baixar_dados.sh` (baixa para `data/raw/` e descompacta em `data/extraido/`).
Fora da nuvem, defina `KAGGLE_API_TOKEN` (ver `.env.example`).

## Testes e auditoria
```bash
pip install -r requirements-dev.txt
python -m pytest -q
python scripts/auditar_pr.py PR-NN
```

## Como o trabalho é feito
O projeto é desenvolvido com subagentes do Claude Code (`.claude/agents/`), com dois portões
humanos: aprovação de hipóteses e merge. O processo está em `agentes/processo.md`, e o
registro de cada etapa em `agentes/registro/`.
