# Relatório — PR-01: ferramentas do processo (download, auditor, uso de IA)

Status: APROVADO PELO PROCESSO (a aprovação do processo não aprova o merge; o portão do merge é humano)
Complexidade: média
Detalhe da criticidade: alta. O auditor é o portão mecânico de todos os PRs e tem achado médio aberto na checagem de ordem (histórico com merge pode aprovar código que a verificação não viu). O `baixar_dados.sh` manipula o token do Kaggle, com achados baixos abertos sobre a entrada do token.
Escopo: 13 arquivos / +1776 −1 linhas (`git diff --shortstat origin/main...HEAD`)
Revisões: 5

## Etapas
| Etapa | Veredito | Resumo (1 linha) |
|---|---|---|
| Verificação (verificador, rodada 6) | APROVADO COM RESSALVAS | Checklists A e B; pytest 129 ok; bandit sem alto; pip-audit sem vulnerabilidades; 1 achado médio e 6 baixos abertos |
| Testes funcionais (qa, rodada 2) | APROVADO COM RESSALVAS | 72 testes funcionais passam e 3 xfail; suíte completa 148 ok; 2 ressalvas baixas abertas |
| Auditoria (script contra origin/main) | APROVADO PELO PROCESSO | Sete checagens OK, incluindo ordem, testes, diff sem `data/` e `.env`, hipóteses e linha de uso de IA |

## Achados que pedem atenção humana

Abertos na verificação (`agentes/registro/PR-01/verificacao.md`):

1. **[média] Checagem de ordem por posição linear, não por ancestralidade.** `scripts/auditar_pr.py:107`, `:122`, `:175` (e `:168`). A comparação usa a posição dos commits (`rev-list --reverse --topo-order`). Com um merge na branch, código que a verificação nunca viu pode ficar numa posição "anterior" e o auditor aprova. O resultado depende da ordem dos pais do merge (com o código como 2º pai, reprova). Evidência do verificador: repositório temporário, `src/a.py` alterado num ramo lateral e trazido por merge; o auditor saiu com `APROVADO PELO PROCESSO`, rc=0. A mesma comparação vale para a regra de `tests/funcionais/` (`:168`).
2. **[baixa] `qa.md` anterior a commits de código e de teste.** `agentes/registro/PR-01/qa.md` (commit ede5a85); `tests/funcionais/test_pr01_funcional.py` (commits aea20e3, 779671f). Na rodada da verificação, o auditor reprovava por `qa.md` e testes alterados depois dele. Os testes só foram reforçados (um `xfail` removido, asserts acrescentados). Nesta auditoria, a checagem de ordem passou contra `origin/main`; a verificação registrada é anterior a esse estado e não foi reexecutada.
3. **[baixa] Token entra cru na configuração do curl.** `scripts/baixar_dados.sh:35`. `printf 'header = "Authorization: Bearer %s"\n'` sem escape. Se `KAGGLE_API_TOKEN` do ambiente tiver `"` ou quebra de linha, vira outra diretiva do curl (por exemplo `output = ...`). `--proto '=https'` continua valendo; o valor não é validado. Reprodução do verificador: duas linhas geradas a partir de um valor com quebra de linha.
4. **[baixa] Leitura do `.env` não trata comentário na linha nem espaços.** `scripts/baixar_dados.sh:24`. `KAGGLE_API_TOKEN=abc # meu token` vira o token `abc # meu token` e o download falha com 401. A mensagem final não aponta a causa. O erro não expõe o segredo.
5. **[baixa] Token do ambiente não removido em dois testes.** `tests/funcionais/test_pr01_funcional.py:414` e `:432`. Os testes passam `env={**os.environ, ...}` sem remover `KAGGLE_API_TOKEN`. O curl falso grava o stdin (com `Authorization: Bearer <token>`) em `tmp_path/stdin`. Os demais testes removem a variável (`:342`; `tests/test_baixar_dados.py:59` e `:101`).
6. **[baixa, bandit reporta média (B108)] Caminho fixo `/tmp/x_qa_pr01`.** `tests/funcionais/test_pr01_funcional.py:249-252`. Se o arquivo existir por outro motivo, o teste falha sem defeito real. Sem risco de segurança: o teste só confere que o arquivo não existe.
7. **[baixa] Código de saída fora do contrato e `--base` com padrão local.** `scripts/auditar_pr.py:18` e `:334`. A docstring promete saída 0 ou 1, mas erros do argparse saem com 2. `--base` tem padrão `main` local; se ele estiver desatualizado, diff e ordem podem incluir commits já na base remota. Nesta auditoria o resultado foi igual com `main` e com `origin/main`, mas nada avisa o usuário. O teste `test_base_separada_com_traco_da_erro_de_argparse_codigo_2` (`tests/funcionais/test_pr01_funcional.py:255-258`) documenta o código 2.

Abertos no teste funcional (`agentes/registro/PR-01/qa.md`):

8. **[baixa] `--base --x` sai com código 2 do argparse.** Mesmo ponto do item 7, reportado pelo QA. Fora do contrato 0/1; sem traceback e sem efeito colateral.
9. **[baixa] Formato do `.env` restrito.** `scripts/baixar_dados.sh:24`. `export KAGGLE_API_TOKEN=...` e linha recuada são ignorados em silêncio (segue sem cabeçalho e o download falha com erro de credencial, sem dica do motivo). Comentário na mesma linha entra no valor. Três `xfail` em `test_baixar_dot_env_variantes` (`tests/funcionais/test_pr01_funcional.py`). Mesmo ponto do item 4. Convém documentar o formato no README ou tratar esses casos.
10. **[observação] Proteção de `data/` é o `.gitignore`.** `data/` ignorado e não forçado no Git não é visto pelo auditor, que só confere o diff. O QA não testa o `.gitignore`. Compatível com o desenho.
11. **[observação] Ordem depende de commit do QA.** O auditor reprova enquanto `qa.md` e os testes funcionais alterados não forem commitados depois de `verificacao.md`. Esperado; o commit do QA deve vir antes de reauditar.

Observações do auditor (não são achados de verificação ou QA):

12. **Registro de QA.** `agentes/registro/uso_ia_execucoes.csv` tem duas linhas de QA, uma por execução: "QA do PR-01 (modo PR)" (rodada 1) e "QA do PR-01, rodada 2". O rótulo "rodada 3" foi corrigido; não há execução sem registro.
13. **Verificação anterior ao estado atual.** O `verificacao.md` (rodada 6) é anterior aos commits de correção do QA. A reverificação do estado atual não foi feita por este auditor, que só executa o script e compila o registro.

## Pendências para o próximo PR de processo
1. **Ordem de commits com merge:** a checagem de ordem de `scripts/auditar_pr.py` compara posições numa lista linear de commits. Usar `git merge-base --is-ancestor` entre o commit de cada etapa e o da seguinte (achado médio da verificação, rodada 6).
2. **Fonte de medição dos tokens dos subagentes:** o contador da sessão principal provavelmente não inclui o consumo dos subagentes; definir de onde vêm os tokens medidos deles (`processo.md`, tabela de uso de IA).

## Descrição do programador
Colada da descrição do PR #3 (`gh api repos/polianacanassa/enefit-case/pulls/3 --jq .body`), depois da verificação:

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

## Uso de IA
```
pr,tarefa_frente,status,complexidade,detalhe_criticidade,escopo_arquivos,escopo_linhas,revisoes,pct_opus_alto,pct_opus_medio,pct_sonnet,pct_haiku,usd_opus_alto,usd_opus_medio,usd_sonnet,usd_haiku,usd_total,notas
PR-01,PR-01,APROVADO PELO PROCESSO,média,"alta: o auditor é o portão mecânico de todos os PRs, com achado médio aberto na checagem de ordem; o download manipula o token do Kaggle",13,1777,5,,,,,,,,,,"Consolidado estimado: nenhuma execução do PR-01 teve tokens ou usd medidos, então pct e usd ficam vazios. Estimativa grosseira do verificador (6 rodadas, opus, esforço não informado): 415000 tokens de entrada e 53000 de saída; programador e QA sem tokens. escopo_linhas = inserções + deleções (+1776 −1). revisoes = 5 voltas ao programador. Rotulo do QA corrigido para rodada 2: as duas execucoes de QA tem linha (achado 12 do relatorio.md). Linha do auditor acrescentada em uso_ia_execucoes.csv. Sessao principal (medido, contador informado pelo usuario; total, sem separar entrada e saida): 154200 tokens alem do download: programador 42000; verificacoes e correcoes 108100; QA 4100. O consumo dos subagentes provavelmente nao entra nesse contador, entao as demais linhas seguem estimadas."
```
