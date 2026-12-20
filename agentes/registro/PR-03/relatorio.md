# Relatório — PR-03: validação temporal e linha de base

Status: REPROVADO PELO PROCESSO
Complexidade: média
Detalhe da criticidade: alta. A validação define o relógio D-2 e o formato de `previsoes_baseline.parquet` que o PR-04 e o painel vão usar; um vazamento aqui contamina todas as comparações seguintes. A decisão 14 (custo em euros com e sem a hora de 4.000 €/MWh) também passa a valer para o PR-04 e o painel.
Escopo: 17 arquivos / +4954 −0 linhas (`git diff --shortstat origin/main...HEAD`, HEAD 1deb2b1)
Revisões: 2 (duas rodadas do programador; a primeira verificação foi "aprovado com ressalvas" e a rodada 2 tratou os achados baixos dela)

Motivo da reprovação (script `scripts/auditar_pr.py`, checagem "Etapas e código na ordem do processo"): a verificação e o QA foram feitos sobre commits anteriores ao último código alterado. O commit `1deb2b1` altera `hipoteses/decisoes.md` (entra na checagem como código do PR) depois de `verificacao.md` (`e1c5359`) e de `qa.md` (`a4e8ac7`). Pelo processo, o PR volta ao programador para nova verificação e novo QA sobre o HEAD atual. Não foi corrigido nem completado aqui.

Um segundo motivo, pela regra do processo (não checado pelo script): o commit `1deb2b1` não tem linha correspondente em `agentes/registro/uso_ia_execucoes.csv` (ver "Achados que pedem atenção humana", item 2).

## Etapas
| Etapa | Veredito | Resumo (1 linha) |
|---|---|---|
| Verificação (verificador, revisão 2, HEAD 0e68170) | APROVADO COM RESSALVAS | Sem achado crítico, alto ou médio; seis achados baixos; pytest 209 ok e 3 xfail (PR-01); `baseline_metricas.json` reproduzido byte a byte; relógio D-2 e cálculo em euros conferidos; bandit e pip-audit sem achado. Verificação feita antes do commit `1deb2b1`. |
| Testes funcionais (qa, HEAD e1c5359) | APROVADO | 58 testes funcionais (47 sintéticos e 11 com dados reais) passaram; critérios de aceite cobertos. QA feito antes do commit `1deb2b1`. |
| Auditoria (script contra origin/main) | REPROVADO PELO PROCESSO | Ordem das etapas FALHOU (verificação anterior ao código `1deb2b1`); demais checagens OK: arquivos de etapa, vereditos, testes, diff sem `data/` e `.env`, hipóteses H02, H14 e F21 aprovadas, linha de uso de IA de cada agente que tem arquivo de etapa. |

## Achados que pedem atenção humana

Todos os achados da verificação (revisão 2) e do QA, copiados sem resumo. Nenhum é crítico.

Bloqueantes pelo processo:

1. **[bloqueante, processo] Verificação e QA anteriores ao último código do PR.** `agentes/registro/PR-03/verificacao.md` (commit `e1c5359`, veredito citado no HEAD `0e68170`); `agentes/registro/PR-03/qa.md` (commit `a4e8ac7`, "HEAD testado: e1c5359"); código posterior: `hipoteses/decisoes.md:103-108` (seção 14, commit `1deb2b1`). Ação pelo processo: nova verificação e novo QA sobre o HEAD atual.
2. **[bloqueante, registro] Commit `1deb2b1` sem linha de uso de IA.** `agentes/registro/uso_ia_execucoes.csv` não tem execução para a alteração de `hipoteses/decisoes.md`; a última linha do PR-03 é a do QA. O commit traz o trailer de sessão Claude (Sonnet 5.5). O script não confere isso; a regra do processo exige a linha. Confirmar quem executou e registrar.

Achados da verificação (revisão 2, `agentes/registro/PR-03/verificacao.md`), todos baixos:

3. **[baixa] Lag escolhido e avaliado nas mesmas janelas.** `src/validacao/executar.py:39`, `:44-47`. Efeito desprezível: 168 h vence as 7 janelas (MAE 69,99 contra 90,56 kWh nas linhas comuns). Já declarado em `src/validacao/executar.py:25-28` e `resultados/FORMATO.md:45`.
4. **[baixa] `prever_lag` não confere chave duplicada.** `src/validacao/baseline.py:23-32`. Só `ler_alvo` checa (`src/validacao/leitura.py:38`), e o PR-04 vai trocar essa leitura. Fonte com duplicata gera previsões duplicadas sem aviso até `validar_formato` ao gravar o parquet.
5. **[baixa] `fim_dados` antes do último corte não é checado.** `src/validacao/janelas.py:39-45`; `src/validacao/executar.py:45`. Janela vazia derruba `rodar` com `KeyError` sem mensagem clara.
6. **[baixa] Base da decisão sobre o pico de 4.000 €/MWh.** `src/validacao/metricas.py:23`; `resultados/FORMATO.md:40-41`. O código cita a H15 para manter a hora e reportar o custo com e sem ela. Em `hipoteses/resultados/H15-picos-de-preco-reais.md:32` isso está como "Implicação proposta". A decisão 14 foi registrada depois (`hipoteses/decisoes.md:103-108`), mas a verificação não cobriu esse commit. Ver item 9 abaixo.
7. **[baixa] Frase ambígua sobre o efeito no total.** `resultados/FORMATO.md:37-39`. "0,009%" é o peso das horas de preço negativo no custo líquido. A diferença entre o custo líquido e a soma em módulo é o dobro (0,018%). Recalculado: soma com preço negativo −1.359,40 € sobre total 15.202.621,01 €.
8. **[baixa] Ramo de outubro da guarda de nulos sem teste sintético.** `src/validacao/leitura.py:25-27`; `tests/validacao/test_validacao.py:178-188`, `:248-261`. Funciona nos dados reais (nulos de 2021-10-31 e 2022-10-30), mas uma regressão nesse ramo não seria pega sem `data/`.

Observações do QA (`agentes/registro/PR-03/qa.md`, "Achados", todas informativas):

9. **Decisão 14 registrada pelo commit `1deb2b1` depois do QA.** `hipoteses/decisoes.md:103-108`. O texto diz "H15 confirmada" e o custo "com e sem a hora de 4.000 €/MWh". O resultado da H15 (`hipoteses/resultados/H15-picos-de-preco-reais.md:32`) diz "Implicação proposta", e a limitação é que só duas horas passam de 1.000 €/MWh e uma delas não tem fonte externa verificada. A decisão está em `decisoes.md`, que diz ser "da revisão humana no portão". Confirmação humana recomendada.
10. **Cobertura de verão é de uma única estação.** Abril a setembro só existe em 2022, porque os dados começam em 2021-09 (`agentes/registro/PR-03/qa.md`, achado 1; também na tarefa, "Riscos conhecidos").
11. **Avaliação e escolha do lag nas mesmas janelas.** Já documentado no código e no `FORMATO.md`; o PR-04 deve separar (`agentes/registro/PR-03/qa.md`, achado 2).
12. **Erro em euros da última janela cobre um dia a menos.** 2.990 linhas de 2023-05-31 sem preço; documentado e testado (`agentes/registro/PR-03/qa.md`, achado 3).
13. **Suíte funcional lenta com dados reais.** Cerca de 2 min por rodar o executor duas vezes sobre ~1,4 milhão de linhas. A própria auditoria passou do limite de 120 s de uma chamada de terminal. Sem `data/`, cerca de 2 s.
14. **Cobertura não exercida fora do PR.** Hora das 02h CET que falta nos preços em março pertence ao PR-02 (`agentes/registro/PR-03/qa.md`, achado 5; também em `tarefa` do PR-03, "Notas para próximas tarefas").

Itens que o programador deixou para tarefa própria (descrição do PR, "Notas para próximas tarefas"): os seis achados baixos acima e a hora das 02h do PR-02. A decisão de tratá-los em outra tarefa é do humano; o processo não a aprova sozinho.

## Descrição do programador
(Colada do corpo do PR #8 no GitHub, `gh api repos/polianacanassa/enefit-case/pulls/8 --jq .body`, sem alteração. Lida só depois da verificação e do QA.)

# PR-03 — Validação temporal e linha de base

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
- Escolha do lag e avaliação usam as mesmas janelas (efeito desprezível com 2 candidatos).
- O erro em euros da última janela cobre um dia a menos que o MAE em kWh.

## Código de terceiros (com links)
Nenhum. Usa `enefit.tratamento_precos` do próprio repositório.

## Notas para próximas tarefas
Achados baixos da verificação (revisão 2) deixados para uma tarefa própria, junto com as observações abaixo:
- Separar a escolha do modelo da avaliação no PR-04 (hoje as mesmas janelas).
- `prever_lag` não checa chave duplicada (só a leitura checa; o PR-04 troca a leitura).
- `fim_dados` antes do último corte gera janela vazia e `KeyError` sem mensagem clara em `rodar`.
- No `FORMATO.md`, "0,009%" é o peso das horas de preço negativo no custo líquido; a diferença para a soma em módulo é 0,018%. Reescrever sem ambiguidade.
- Teste sintético para o ramo de outubro da guarda de nulos (hoje só março; nos dados reais funciona).
- A hora das 02h CET que falta nos preços em março pertence ao PR-02.

## Processo
Verificação: aprovado com ressalvas (revisão 2, só achados baixos). QA: aprovado. Auditoria: pendente.

https://claude.ai/code/session_01Afg293XAxfVdS67fbGbzNC

---
_Generated by [Claude Code](https://claude.ai/code)_

## Uso de IA
```
pr,tarefa_frente,status,complexidade,detalhe_criticidade,escopo_arquivos,escopo_linhas,revisoes,pct_opus_alto,pct_opus_medio,pct_sonnet,pct_haiku,usd_opus_alto,usd_opus_medio,usd_sonnet,usd_haiku,usd_total,notas
PR-03,PR-03,REPROVADO PELO PROCESSO,média,alta: define o relógio D-2 e o formato de previsoes_baseline.parquet que o PR-04 e o painel vão usar; a decisão 14 (custo em euros com e sem o pico de 4.000 €/MWh) vale para os próximos PRs,17,4954,2,,,,,,,,,,"Consolidado de uso_ia_execucoes.csv (frente PR-03): programador 3 execuções (inicial, revisão 1, revisão 2), verificador 3 (inicial, revisão 1, revisão 2), qa 1, auditor 1. Tokens e usd não medidos em nenhuma execução do PR; pct_* e usd_* ficam vazios e os valores são estimados (fonte estimado). escopo_linhas = inserções + deleções de git diff --shortstat origin/main...HEAD (HEAD 1deb2b1). Status pelo script contra origin/main: a ordem falhou (verificação e QA antes do commit 1deb2b1, que altera hipoteses/decisoes.md). Segundo motivo pela regra do processo: o commit 1deb2b1 não tem linha em uso_ia_execucoes.csv; o autor da execução precisa ser confirmado. Ver relatorio.md."
```
