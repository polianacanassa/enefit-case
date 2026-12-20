# Relatório — PR-03: validação temporal e linha de base

Status: APROVADO PELO PROCESSO
Complexidade: média
Detalhe da criticidade: alta. A validação define o relógio D-2 e o formato de `previsoes_baseline.parquet` que o PR-04 e o painel vão usar; um vazamento aqui contamina todas as comparações seguintes. A decisão 14 (custo em euros com e sem a hora de 4.000 €/MWh) também passa a valer para o PR-04 e o painel.
Escopo: 19 arquivos / +5326 −0 linhas (`git diff --shortstat origin/main...HEAD`, HEAD 4987187)
Revisões: 3 (voltas do programador após a implementação inicial: revisões 1, 2 e 3)

Auditoria: branch `claude/amazing-mendel-r5030k` (PR https://github.com/polianacanassa/enefit-case/pull/8), HEAD auditado `4987187a7a11b590369df4b584011480909f78ef` após `git fetch origin`, base `origin/main` 8470653. Este relatório substitui o anterior, que descrevia o HEAD `1deb2b1` e foi REPROVADO PELO PROCESSO pela ordem das etapas e pela falta de linha de uso de IA do commit `1deb2b1`.

**O que "APROVADO PELO PROCESSO" significa:** o script `scripts/auditar_pr.py PR-03` não encontrou falha de processo (7 checagens OK). Não é aprovação do merge: o portão do merge continua com revisão humana. O PR pode seguir para esse portão.

Ordem conferida: último commit de código (`src/`, `tests/validacao/`, `resultados/`, `hipoteses/`) é `6f88bf1` (22:21); `verificacao.md` é do commit `ca9898d` (22:31), posterior ao código; `qa.md` é do commit `4987187` (22:45), posterior ao código e à verificação. O commit `4987187` altera também `tests/funcionais/test_pr03_funcional.py`, o que é permitido até o commit do `qa.md`.

Histórico de rodadas (pelo registro): verificação revisão 1 (`c5689d0`) aprovado com ressalvas; verificação revisão 2 (`e1c5359`) aprovado com ressalvas; QA revisão 2 (`a4e8ac7`) aprovado; verificação revisão 3 (`ca9898d`) aprovado com ressalvas; QA revisão 3 (`4987187`) aprovado.

## Etapas
| Etapa | Veredito | Resumo (1 linha) |
|---|---|---|
| Implementação (programador, revisão 3) | — (entrega, sem veredito) | `tarefa.md` presente; commits da implementação e das revisões 1 a 3; último commit de código `6f88bf1`. |
| Verificação (verificador, revisão 3, HEAD df4bf9c) | APROVADO COM RESSALVAS | Sem achado crítico, alto ou médio; cinco achados baixos; pytest 271 passed e 3 xfailed (xfail do PR-01, com dados reais); bandit e pip-audit sem achado relevante; relógio D-2, unidades, pico e preço só na avaliação conferidos. |
| Testes funcionais (qa, HEAD ca9898d; `qa.md` no commit 4987187) | APROVADO | 126 testes passaram em `tests/funcionais/test_pr03_funcional.py` e `tests/validacao` (87 funcionais, 14 com dados reais); critérios de aceite cobertos; nenhum achado funcional. |
| Auditoria (auditor, script contra origin/main) | APROVADO PELO PROCESSO | 7 checagens OK: arquivos de etapa, vereditos válidos, ordem das etapas e do código, testes passando no HEAD 4987187, diff sem `data/` e `.env`, hipóteses H02, H14, H15 e H27 existentes e aprovadas, linha de uso de IA para cada agente do PR. |

## Achados que pedem atenção humana

Os achados da verificação (revisão 3, `agentes/registro/PR-03/verificacao.md`) e do QA, copiados sem resumo. Nenhum é crítico, alto ou médio. Os cinco achados baixos da verificação seguem abertos: a verificação não foi refeita depois deles, e o registro não traz prova de que foram tratados.

1. **[baixa, verificação revisão 3, achado 1] Teste desatualizado do critério de escolha do lag.** `tests/funcionais/test_pr03_funcional.py:428-430`. O teste confere o menor `mae_kwh_nas_linhas_comuns`, mas o código escolhe por `mae_escolha` (J1 a J4, `src/validacao/executar.py:45`), que é o critério documentado em `resultados/FORMATO.md:44-46`. O teste passa porque, nos dados reais, os dois critérios dão 168 h. Se divergirem, ele não protege o critério atual. Nos dados reais: `mae_kwh_escolha` 67,62 (168 h) contra 88,93 (48 h); `mae_kwh_nas_linhas_comuns` 69,99 contra 90,56.
2. **[baixa, verificação revisão 3, achado 2] Robustez de `janelas_vencidas`.** `src/validacao/executar.py:50-53` e `src/validacao/janelas.py:44`. Janela sem linhas em comum para algum lag derruba `rodar` com `KeyError` em vez de mensagem clara; `janelas_crescentes([], ...)` levanta `IndexError` em `cs[-1]`. Função que o PR-04 vai reutilizar. Com `janelas_padrao()` isso não ocorre.
3. **[baixa, verificação revisão 3, achado 3] Colisão do nome `enefit`.** `src/validacao/leitura.py:48`. O pacote do Kaggle em `data/extraido/enefit/` tem o mesmo nome; se `data/extraido` estiver no `sys.path` antes de `src`, `import enefit` carrega o pacote externo. O comando documentado (`resultados/FORMATO.md:6`, `PYTHONPATH=src`, raiz do repositório) não é afetado. A colisão já existe no `main`; o diff só acrescenta o ponto de importação.
4. **[baixa, verificação revisão 3, achado 4] Sinal omitido no texto do 0,009%.** `resultados/FORMATO.md:39`. As horas de preço negativo reduzem o custo líquido (−0,0089% do `erro_eur` total); o texto omite o sinal. A segunda frase do trecho (o total em módulo seria 0,018% maior) está correta.
5. **[baixa, verificação revisão 3, achado 5] Registros desatualizados.** `agentes/registro/PR-03/relatorio.md`, `agentes/registro/PR-03/qa.md:5` e `agentes/registro/uso_ia.csv`. A verificação achou os três descrevendo HEADs antigos. Nesta auditoria o `relatorio.md` e a linha do PR-03 em `uso_ia.csv` foram refeitos. O `qa.md` ainda diz "HEAD testado: ca9898d", mas o arquivo de testes mudou no commit `4987187` que o acompanha; o script rodou os testes no HEAD 4987187 e passaram. Vale o QA atualizar a referência.

Achados adicionais da auditoria (não são do verificador, são pontos de decisão humana):

6. **Decisão 14 sem portão registrado.** Commit `1deb2b1` (autor Claude, sessão principal) acrescenta a decisão 14 em `hipoteses/decisoes.md:103-108`, sem agente de hipótese. O verificador registrou que não consegue confirmar quem aprovou a decisão. Confirmar no portão humano que a decisão 14 foi aprovada e que ela vale para o PR-04 e o painel. A linha de uso de IA dessa alteração existe agora (`sessao principal`, frente PR-03).
7. **Voltas com veredito "aprovado com ressalvas".** As revisões 1, 2 e 3 do programador vieram depois de verificações com ressalvas, não de reprovação. `agentes/processo.md` prevê volta ao programador quando uma etapa reprova. O número de revisões (3) segue o registro; se a prática de voltar por ressalvas vale como regra, é decisão do processo, não do auditor.
8. **Uso de IA estimado.** Nenhuma execução do PR-03 tem tokens ou usd medidos; todas as linhas são `estimado`, e `pct_*` e `usd_*` ficam vazios em `uso_ia.csv`.
9. **Fonte externa do pico de 4.000 €/MWh.** Citada na H02 e na H15 (regulador da Estônia). A verificação não a reabriu, por estar fora do escopo estático.
10. **Leitura do `train.csv` provisória.** `src/validacao/leitura.py` será trocada pela de `src/dados/` no PR-04 (já listado como risco na descrição).

## Descrição do programador

Copiada do corpo do PR #8 (`gh api repos/polianacanassa/enefit-case/pulls/8 --jq .body`), colada depois da verificação e do QA:

---
## Objetivo
Validação temporal que simula o relógio dos dados (previsão de D só com alvo até D-2) e linha de base com lag de 168 h e 48 h (tarefa: `agentes/registro/PR-03/tarefa.md`).

## O que mudou
- `src/validacao/`: leitura mínima do `train.csv` (descarta os 528 alvos nulos e rejeita qualquer nulo fora das 03h dos dias de troca de horário), janelas crescentes (7 janelas bimestrais, abr/2022 a mai/2023, cobrindo abr–set), baseline com lag, métricas (MAE geral, por `is_consumption`, por segmento e por janela; erro em euros = |erro_kwh| × preço ÷ 1000, com e sem a hora de 4.000 €/MWh) e formato de saída.
- `resultados/FORMATO.md` documenta `previsoes_baseline.parquet` (fora do Git), incluindo cobertura, horas sem preço e preço negativo; `resultados/baseline_metricas.json` guarda os agregados das duas linhas de base.
- `tests/validacao/` (testes do código) e `tests/funcionais/test_pr03_funcional.py` (QA): relógio D-2 com teste de intrusão, métricas reproduzíveis, formato, casos extremos.
- `requirements.txt`: só `pyarrow` (gravar parquet).
- `hipoteses/decisoes.md`: decisão 14 (H15), picos de preço ficam no dado e o custo é reportado com e sem a hora de 4.000 €/MWh.
- Resultado: lag de 168 h vence as 7 janelas (MAE 69,99 contra 90,56 kWh nas linhas comuns).

## Decisões e alternativas descartadas
- Escolha do melhor lag no MAE das linhas que as duas cobrem, para não premiar quem cobre menos.
- Lag abaixo de 48 h levanta erro (vazamento). `data_alvo_usada` vem da linha-fonte da junção, não é recalculada.
- O preço de D entra só na avaliação.
- O parquet traz só linhas com previsão (5.200 linhas de alvo ficam de fora com lag de 168 h) e deixa preço e `erro_eur` nulos nas 2.990 linhas de 2023-05-31 sem preço. Preço negativo gera `erro_eur` negativo (custo líquido). Tudo documentado no `FORMATO.md`.

## Como testar localmente
```bash
python -m pytest -q
PYTHONPATH=src python -m validacao.executar --dados data/extraido --saida resultados
```

## Riscos conhecidos
- A leitura do `train.csv` é provisória; o PR-04 a troca pela de `src/dados/`.
- Abr–set só existe em 2022 nos dados: a cobertura de verão é de uma única estação.
- O lag é escolhido nas janelas J1–J4 e avaliado fora da escolha em J5–J7 (168 h: 73,22 kWh contra 92,78 kWh). Com mais candidatos o PR-04 deve manter a separação.
- O erro em euros da última janela cobre um dia a menos que o MAE em kWh.

## Código de terceiros (com links)
Nenhum. Usa `enefit.tratamento_precos` do próprio repositório.

## Notas para próximas tarefas
Os achados baixos da verificação (revisão 2) foram tratados na revisão 3: escolha separada da avaliação, chave duplicada em `prever_lag`, `fim_dados` antes do último corte, texto do 0,009% e teste do ramo de outubro. Resta:
- A hora das 02h CET que falta nos preços em março pertence ao PR-02.
- A cobertura de verão é de uma única estação (dados só têm abr–set de 2022).

## Processo
Revisão 3 em verificação, QA e auditoria (a auditoria anterior reprovou pela ordem das etapas e pelo registro de IA do commit da decisão 14).

https://claude.ai/code/session_01Afg293XAxfVdS67fbGbzNC

---
_Generated by [Claude Code](https://claude.ai/code)_
---

Observação do auditor: a descrição acima menciona os achados baixos da revisão 2 como tratados; os cinco achados baixos da revisão 3 não aparecem nela (ver itens 1 a 5 acima).

## Uso de IA
Linha em `agentes/registro/uso_ia.csv` (valores estimados; ver nota):

```
PR-03,PR-03,APROVADO PELO PROCESSO,média,alta: define o relógio D-2 e o formato de previsoes_baseline.parquet que o PR-04 e o painel vão usar; a decisão 14 (custo em euros com e sem a hora de 4.000 €/MWh) vale para os próximos PRs,19,5326,3,,,,,,,,,,"Auditoria de 2026-12-20 contra origin/main (8470653), HEAD 4987187 apos git fetch origin. Status pelo script scripts/auditar_pr.py: APROVADO PELO PROCESSO (7 checagens OK); este status nao aprova o merge. Consolidado de uso_ia_execucoes.csv (frente PR-03): programador 4 execucoes (inicial e revisoes 1 a 3), verificador 4 (inicial e revisoes 1 a 3), qa 2 (revisao 2 e revisao 3), auditor 2 (auditoria anterior contra 1deb2b1, reprovada; esta auditoria), sessao principal 1 (decisao 14, commit 1deb2b1). Tokens e usd nao medidos em nenhuma execucao: pct_* e usd_* ficam vazios e os valores sao ESTIMADOS (fonte estimado). escopo = git diff --shortstat origin/main...HEAD: 19 arquivos, 5326 insercoes, 0 delecoes. Ordem: ultimo codigo 6f88bf1 (22:21), verificacao ca9898d (22:31), QA 4987187 (22:45). revisoes = 3 voltas ao programador; as verificacoes 1 a 3 sairam aprovado com ressalvas (sem reprovacao), e o processo so prevê volta por reprovacao; registrado para decisao humana. Cinco achados baixos da verificacao 3 seguem sem verificacao posterior."
```

Consolidado por agente (de `agentes/registro/uso_ia_execucoes.csv`, frente PR-03): programador 4 (inicial e revisões 1 a 3), verificador 4 (inicial e revisões 1 a 3), qa 2 (revisões 2 e 3), auditor 2 (auditoria anterior contra `1deb2b1`, reprovada, e esta), sessão principal 1 (decisão 14, commit `1deb2b1`). Tokens e usd não medidos; a fonte é `estimado` em todas as linhas.
