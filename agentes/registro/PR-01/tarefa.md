# PR-01 — Ferramentas do processo

## Objetivo
Ferramentas do processo.

## Escopo
1. `scripts/baixar_dados.sh`: baixa de
   https://api.kaggle.com/v1/competitions/data/download-all/predict-energy-behavior-of-prosumers
   para `data/raw/enefit.zip` e descompacta em `data/extraido/`. Sem credencial no código: na nuvem, quem
   autentica é o proxy; localmente, se `KAGGLE_API_TOKEN` existir, envia como `Authorization: Bearer`.
   Documentar a variável em `.env.example`.
2. `scripts/auditar_pr.py PR-NN`: faz as checagens descritas no prompt do auditor
   (`.claude/agents/auditor.md`), incluindo uma linha em `agentes/registro/uso_ia_execucoes.csv` para cada
   agente que rodou no PR (frente PR-NN). Saída: relatório em texto e código de saída 0 (aprovado) ou
   1 (reprovado).
3. Cabeçalho de `agentes/registro/uso_ia.csv` com os campos do `processo.md`.
4. Testes em `tests/` para o `auditar_pr.py`.

## Critérios de aceite
- O auditor reprova um PR sem `verificacao.md`, sem veredito ou sem linha de uso de IA, e aprova um PR completo.
- O `baixar_dados.sh` não tem credencial no código.

## Fora do escopo
Dados, modelo, painel.

## Hipóteses relacionadas
Nenhuma.
