# Relatório — PR-01: ferramentas do processo (download, auditor, uso de IA)

Status: APROVADO PELO PROCESSO (a aprovação do processo não aprova o merge; o portão do merge é humano)
Complexidade: média
Detalhe da criticidade: alta. O auditor é o portão mecânico de todos os PRs e tem três achados médios abertos na verificação rodada 7: checagem de ordem por posição linear (não por ancestralidade), isenção de `agentes/*.md` na checagem de ordem e relatório/escopo desatualizados na época. O `baixar_dados.sh` manipula o token do Kaggle, com achados baixos abertos sobre a entrada do token.
Escopo: 15 arquivos / +1963 −1 linhas (`git diff --shortstat origin/main...HEAD`, HEAD 8061666)
Revisões: 6

## Etapas
| Etapa | Veredito | Resumo (1 linha) |
|---|---|---|
| Verificação (verificador, rodada 7) | APROVADO COM RESSALVAS | Checklists A e B no diff inteiro; pytest 153 ok e 3 xfail; bandit sem alto; pip-audit sem vulnerabilidades; 3 achados médios e 5 baixos abertos |
| Testes funcionais (qa, 3ª execução) | APROVADO COM RESSALVAS | Suíte 164 ok e 3 xfail; 11 testes novos para a isenção de `agentes/*.md`; 2 ressalvas baixas abertas e 3 observações |
| Auditoria (script contra origin/main) | APROVADO PELO PROCESSO | Sete checagens OK no HEAD 8061666 (ordem, testes, diff sem `data/` e `.env`, hipóteses, uso de IA) |

## Achados que pedem atenção humana

Todos os achados abertos, copiados da verificação e do QA. Nada foi resumido nem removido.

Abertos na verificação (rodada 7, `agentes/registro/PR-01/verificacao.md`):

1. **[média] Relatório e linha consolidada com "APROVADO" enquanto o HEAD reprovava.** `agentes/registro/PR-01/relatorio.md:3`, `:6`, `:12-14`; `agentes/registro/uso_ia.csv:2`; `agentes/registro/uso_ia_execucoes.csv:21`. O verificador registrou que o commit 9237a6d alterou código depois da verificação e do QA anteriores, que o escopo estava desatualizado e que a linha 21 do CSV dizia "sem nova verificação nem novo QA". Nesta auditoria, o relatório foi sobrescrito com o escopo atual (15 arquivos, +1963 −1), a linha consolidada foi atualizada e a verificação e o QA foram refeitos depois da revisão 6. Evidência do verificador: auditor reprova com `--comando-testes true` no estado da verificação; em repositório temporário, o auditor passa a aprovar depois de um commit de `verificacao.md` e de um commit de `qa.md`.
2. **[média] Isenção de `agentes/*.md` na checagem de ordem é larga.** `scripts/auditar_pr.py:50-54`. `fora_do_codigo()` tira da checagem qualquer `agentes/**/*.md`, e não só documentos descritivos como `evolucao-processo.md`. Inclui `agentes/processo.md`, que é normativo (etapas, ordem, campos do CSV, modelo por papel). Hoje `processo.md` pode mudar depois da verificação e do QA sem o auditor acusar. Subpastas novas em `agentes/` também ficam isentas. Os testes novos (`tests/test_auditar_pr.py:333-344`) cobrem `evolucao-processo.md` e quatro casos fora de `agentes/`, mas nenhum cobre `processo.md`. Evidência: `agentes/processo.md` depois do QA → APROVA; `agentes/sub/qualquer.md` → APROVA; `agentes/x.MD` → REPROVA; `tests/funcionais/conftest.py` → REPROVA.
3. **[média, repetido; registrado como pendência pelo próprio PR] Ordem por posição linear, não por ancestralidade.** `scripts/auditar_pr.py:112-117`, `:120-130`, `:169-183`. A ordem é comparada pela posição numa lista linear (`rev-list --reverse --topo-order`) e pelo último commit de `git log -1 -- arquivo`. Código alterado num ramo lateral e trazido por merge depois do QA passa. A regra dos testes do QA (`:169-176`) herda o problema. `agentes/evolucao-processo.md:28` reconhece o ponto e propõe `git merge-base --is-ancestor`. Evidência: repositório temporário com tarefa e `src/a.py`; ramo `lado` altera `src/a.py`; verificação e QA em `pr`; `git merge pr` dentro de `lado` faz o auditor aprovar com "[OK] Etapas e código na ordem do processo".
4. **[baixa] Título de `evolucao-processo.md` desatualizado.** `agentes/evolucao-processo.md:5` diz "PR-01: 6 verificações, 5 revisões". O registro já tem a revisão 6 e a verificação rodada 7 (`uso_ia_execucoes.csv`). Repetido: o título não acompanha a contagem.
5. **[baixa] Docstring da checagem 3 não cita as exclusões.** `scripts/auditar_pr.py:9-12`; `agentes/processo.md`; `.claude/agents/auditor.md:15`. A docstring cita a regra de `tests/funcionais/`, mas não a exclusão de `agentes/registro/` nem a de `agentes/*.md`. Nem `processo.md` nem `auditor.md` documentam quais caminhos ficam fora do "código do PR". Evidência: `grep` sem ocorrência sobre as exclusões.
6. **[baixa, repetido] Token entra cru na configuração do curl.** `scripts/baixar_dados.sh:35`. `printf 'header = "Authorization: Bearer %s"\n'` sem escape. Valor com `"` ou quebra de linha vira outra diretiva do curl. `--proto '=https'` limita o estrago; nada é validado.
7. **[baixa, repetido; pendência registrada] `.env` lido só no formato restrito.** `scripts/baixar_dados.sh:24`. `export`, linha recuada e comentário no fim da linha são ignorados ou entram no valor, sem mensagem que aponte a causa. O segredo não é exposto. Três xfail em `test_baixar_dot_env_variantes` (`tests/funcionais/test_pr01_funcional.py`). Pendência em `agentes/evolucao-processo.md:30`.
8. **[baixa, repetido] Código de saída fora do contrato e `--base` com padrão local.** `scripts/auditar_pr.py:18`, `:341`, `:348`. A docstring promete saída 0 ou 1, mas erros do argparse saem com 2. `--base` tem padrão `main` local, que na sessão da verificação estava 7 commits atrás de `origin/main`, sem aviso. O teste `test_base_separada_com_traco_da_erro_de_argparse_codigo_2` documenta o código 2.

Abertos no teste funcional (3ª execução, `agentes/registro/PR-01/qa.md`):

9. **[baixa] `--base --x` sai com código 2 do argparse.** Mesmo ponto do item 8, reportado pelo QA. Fora do contrato 0/1; sem traceback e sem efeito colateral. Caso `--base --output=...` marcado como ressalva na tabela de casos extremos.
10. **[baixa] Formato do `.env` restrito.** Mesmo ponto do item 7, reportado pelo QA (`scripts/baixar_dados.sh:24`). `export KAGGLE_API_TOKEN=...` e linha recuada são ignorados em silêncio; comentário na mesma linha entra no valor e gera cabeçalho inválido. Convém documentar o formato aceito no README ou tratar esses casos.

Observações do QA (não são achados abertos de veredito; o próprio QA as classifica assim):

11. **[observação] `data/` protegido só pelo `.gitignore`.** `data/` ignorado e não forçado no Git não é visto pelo auditor, que só confere o diff. O QA não testa o `.gitignore`. Compatível com o desenho.
12. **[observação] Isenção de `agentes/**/*.md` é larga.** Vale para qualquer `.md` sob `agentes/`, inclusive subpastas e prompts de agentes. Se prompts de agentes forem tratados como código do processo, a regra é larga demais. Compatível com a decisão no portão, mas é decisão humana (ver item 2).
13. **[observação] Ordem depende de commit do QA.** O auditor reprova enquanto `qa.md` e os testes funcionais alterados não forem commitados depois de `verificacao.md`. Esperado.

Resolvido desde o QA anterior (não é achado aberto): etapa modificada e não commitada agora reprova na ordem; o xfail correspondente virou teste normal.

Observações do auditor (não são achados de verificação ou QA):

14. **Sequência da exceção no portão.** Após a verificação 6 (commit 6a1108c), foi aprovada a regra de `agentes/*.md` fora do código, com só testes reexecutados (revisão 6, commit 9237a6d, registrada em `uso_ia_execucoes.csv`). Depois dela foram feitas a verificação rodada 7 e a 3ª execução do QA. O verificador registrou que a decisão do portão só aparece no registro e que não conseguiu verificar o alcance dela (`verificacao.md`, "O que não consegui verificar").
15. **Estado do auditor.** A verificação rodada 7 registrou o auditor reprovando por ordem no HEAD ad8c89c, e o QA registrou reprovação em 6a1108c antes do commit do `qa.md`. No HEAD 8061666 o script aprova. Esta aprovação vale só para a ordem de commits atual.
16. **Descrição do programador diz "5 revisões"** e o registro conta 6 (a revisão 6 veio depois da descrição). A descrição abaixo está copiada sem alteração.
17. **Tokens.** Os tokens medidos cobrem só a sessão principal (154200 além do download). O restante das execuções é estimado ou não medido, e o consumo dos subagentes provavelmente não entra no contador.
18. **Pendências do processo** estão em `agentes/evolucao-processo.md`: ordem com `git merge-base --is-ancestor`, fonte de medição dos tokens dos subagentes, formato do `.env`, uniformização de `escopo_linhas`, e as rodadas de verificação demais deste PR.

## Descrição do programador
Colada da descrição do PR #3 (`gh api repos/polianacanassa/enefit-case/pulls/3 --jq .body`), depois da verificação:

---
## Objetivo
Ferramentas do processo (PR-01): download dos dados, auditor determinístico do PR e cabeçalho do consolidado de uso de IA. Tarefa em `agentes/registro/PR-01/tarefa.md`.

## O que mudou
- `scripts/baixar_dados.sh`: baixa o zip do Kaggle para `data/raw/enefit.zip` e descompacta em `data/extraido/`. Sem credencial no código: na nuvem o proxy autentica; localmente, `KAGGLE_API_TOKEN` (do ambiente ou da linha `KAGGLE_API_TOKEN=` do `.env`, lido sem executar o arquivo) vai como `Authorization: Bearer`, por stdin do curl. A resposta só substitui o zip anterior se for um zip íntegro.
- `.env.example`, `requirements-dev.txt` (`pytest>=8,<10`) e README (download, testes e auditoria).
- `scripts/auditar_pr.py PR-NN`: sete checagens (arquivos de etapa, vereditos, ordem, testes, diff sem `data/` e `.env`, hipóteses aprovadas, linha de uso de IA por agente). Saída 0 (aprovado) ou 1 (reprovado). A ordem vale por commit: tarefa, código, verificação e QA em commits sucessivos; código alterado ou apagado depois da verificação, etapa ou código não commitado, e teste do QA alterado depois do `qa.md` reprovam. O histórico da branch conta (arquivo criado e apagado não escapa).
- `agentes/registro/uso_ia.csv`: cabeçalho com os campos do `processo.md`.
- Testes: `tests/test_auditar_pr.py`, `tests/test_baixar_dados.py` e `tests/funcionais/` (do QA).

## Decisões e alternativas descartadas
- Ordem pelas posições dos commits, não por data; `git log --follow` descartado (arquivos idênticos herdavam a data errada).
- "Uma linha de uso de IA por agente" é checagem, não gravação; nome do agente exato ou seguido de espaço.
- Só biblioteca padrão; nenhuma dependência nova além do `pytest` de desenvolvimento.
- Esta branch passou por 5 revisões a partir de achados do verificador e do QA (ver `verificacao.md` e `qa.md`).

## Como testar localmente
```bash
pip install -r requirements-dev.txt
python3 -m pytest -q
python3 scripts/auditar_pr.py PR-01 --base origin/main
./scripts/baixar_dados.sh   # opcional; baixa ~244 MB
```

## Riscos conhecidos
- Ordem das etapas compara posição numa lista linear de commits; com merges dentro da branch pode aprovar a mais (achado médio aberto da verificação 6).
- Token do ambiente entra sem escape no `--config` do curl; `.env` só aceita `KAGGLE_API_TOKEN=valor` na margem esquerda, sem comentário na linha.
- `--base` padrão é o `main` local; erro de argumento do argparse sai com 2.
- Fonte da medição de uso de IA ainda indefinida (`processo.md`); as linhas do PR-01 estão `estimado`, sem tokens.
- Download real do Kaggle não testado (curl falso nos testes).

## Código de terceiros (com links)
Nenhum.

## Notas para próximas tarefas
- Checar ancestralidade (`git merge-base --is-ancestor`) na ordem das etapas.
- Tratar `export`, recuo e comentário no `.env`; escapar o token no `--config`.
- Definir a fonte de medição de uso de IA e `--base` padrão `origin/main`.

https://claude.ai/code/session_01Afg293FKEFv7Fgbm1Muswy

---
_Generated by [Claude Code](https://claude.ai/code)_
---

## Uso de IA
```
pr,tarefa_frente,status,complexidade,detalhe_criticidade,escopo_arquivos,escopo_linhas,revisoes,pct_opus_alto,pct_opus_medio,pct_sonnet,pct_haiku,usd_opus_alto,usd_opus_medio,usd_sonnet,usd_haiku,usd_total,notas
PR-01,PR-01,APROVADO PELO PROCESSO,média,"alta: o auditor é o portão mecânico de todos os PRs, com 3 achados médios abertos na verificação (checagem de ordem por posição linear; isenção de agentes/*.md; relatório e escopo desatualizados na época); o download manipula o token do Kaggle",15,1964,6,,,,,,,,,,"Consolidado atualizado na auditoria final: HEAD 8061666, verificacao rodada 7 (aprovado com ressalvas) e QA 3a execucao (aprovado com ressalvas); status pelo script contra origin/main: APROVADO PELO PROCESSO. escopo_arquivos e escopo_linhas vem de git diff --shortstat origin/main...HEAD (15 arquivos, +1963 -1); escopo_linhas = insercoes + delecoes = 1964 (o relatorio mostra +1963 -1). revisoes = 6 voltas ao programador. Excecao decidida no portao: apos a verificacao 6, a regra de agentes/*.md fora do codigo foi aprovada com so testes reexecutados (revisao 6); depois houve nova verificacao (rodada 7) e novo QA (3a execucao). Sessao principal (medido, contador informado pelo usuario; total, sem separar entrada e saida): 154200 tokens alem do download: programador 42000; verificacoes e correcoes 108100; QA 4100. O consumo dos subagentes provavelmente nao entra nesse contador. O restante dos tokens das execucoes e estimado (grosseiro, pelo tamanho do contexto) ou nao medido; pct_* e usd_* ficam vazios porque nao ha medicao direta por modelo. Rotulo do QA: 3 execucoes registradas (modo PR; rodada 2; reexecucao enxuta). A descricao do PR #3 diz 5 revisoes; o registro conta 6, pois a revisao 6 veio depois da descricao."
```
