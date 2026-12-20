# Verificação — PR-01

Veredito: APROVADO COM RESSALVAS

Diff julgado: `git diff origin/main...claude/clever-johnson-45fgwn`, com a branch em `2f69c89` (terceira rodada). Hipóteses relacionadas: nenhuma.

Execuções:
- `python -m pytest -q`: 62 testes passaram.
- `bandit -r scripts tests` (1.9.4): só achados de severidade baixa (B404, B603 e B607 pelo uso de `subprocess` com lista de argumentos, sem `shell=True`; B101 por `assert` nos testes). Nenhum é relevante.
- `pip-audit -r requirements-dev.txt` (2.10.1): "No known vulnerabilities found".
- `python scripts/auditar_pr.py PR-01 --base origin/main`: saiu com código 1. Faltam `qa.md` e o veredito do QA. A ordem também falha porque o `verificacao.md` versionado é anterior aos commits `31a2e49` e `3d87dd5`, que mudaram código. Esse é o comportamento esperado: a ordem só fica certa depois que esta verificação for commitada.
- Fiz checagens de borda em repositórios temporários no scratchpad, usando `construir()` dos testes do PR. Os resultados estão na tabela abaixo.

## Achados
| # | Severidade (crítica/alta/média/baixa) | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| 1 | média | A (afirmação sem evidência) / integridade do processo | `scripts/auditar_pr.py:10`, `:186`, `:192-193` | A docstring diz que "código alterado depois da verificação reprova". Mas `arquivos_alterados` descarta arquivos apagados (`--diff-filter=d`), e é dessa lista que `checar_ordem` tira o "código do PR". Com isso, apagar um arquivo de código num commit posterior à verificação e ao QA passa na auditoria. A exclusão foi pensada para a regra de `data/`, mas também esconde mudança de código na checagem de ordem. | Repositório temporário: PR completo, depois `src/modulo.py` apagado e commitado após o QA. Resultado de `auditar()`: `(True, {})`, ou seja, aprovado. Um rename no mesmo ponto reprova, como deveria. |
| 2 | baixa | A (afirmação sem evidência) / B (`data/` fora do Git) | `scripts/auditar_pr.py:176-179` | A docstring diz que o critério "data/ na raiz" é "a regra do .gitignore". Não é: o padrão `data/` do `.gitignore` não tem barra inicial, então vale para qualquer pasta `data/` em qualquer nível. Um arquivo de dados forçado (`git add -f`) numa subpasta `data/` passa no auditor. A escolha de liberar `src/enefit/data/carga.py` está testada e pode ser intencional, mas a justificativa escrita está errada e não há outra salvaguarda (por exemplo, `*.csv` fora de `agentes/registro/`). | `.gitignore:1` contém `data/`. Repositório temporário com `notebooks/data/train.csv` no commit do código: `auditar()` devolveu `(True, {})`. |
| 3 | baixa | A (afirmação sem evidência em teste) | `tests/test_baixar_dados.py:105` | O teste `test_zip_parcial_nao_fica_quando_o_download_falha` deveria provar que o temporário é apagado quando o download falha. Ele só procura `*.zip`, e o temporário se chama `enefit.zip.parcial`, que esse glob não pega. Sem o `trap` de `scripts/baixar_dados.sh:31`, o teste continua passando. O script em si limpa corretamente: com o `trap`, a pasta `data/raw/` fica vazia. | Rodei o teste contra uma cópia do script sem a linha do `trap`: o teste passou (`1 passed`) e sobrou `data/raw/enefit.zip.parcial`. |
| 4 | baixa | B (validação de entrada) | `scripts/baixar_dados.sh:24`, `:35` | O token é interpolado sem escape num arquivo de configuração do curl (`header = "...%s"`). Se o valor tiver `"`, `\` ou quebra de linha (possível pela variável de ambiente), ele injeta diretivas novas no `--config`, como `output` ou `url`. A leitura do `.env` também pega comentário no fim da linha (`KAGGLE_API_TOKEN=abc # nota` vira o token `abc # nota`) e ignora a forma `export KAGGLE_API_TOKEN=`. O token é do próprio operador, por isso o risco é baixo. | `printf 'header = "Authorization: Bearer %s"\n' "$(printf 'abc"\noutput = "/tmp/x')"` gera duas diretivas: `header = "Authorization: Bearer abc"` e `output = "/tmp/x"`. |
| 5 | baixa | A (afirmação sem evidência) | `agentes/registro/uso_ia_execucoes.csv:6`, `:8`, `:10` | As três linhas do programador têm `fonte=estimado`, mas `esforco`, `tokens_entrada`, `tokens_saida` e `usd` estão vazios, ou seja, não há estimativa nenhuma. A consolidação em `uso_ia.csv` (percentuais e US$ por modelo) não tem como ser calculada com essas linhas. | `2026-12-20,PR-01,programador,claude-sonnet-5-5,,,,,estimado,"...tokens e usd nao medidos..."` |

Itens do checklist B conferidos sem achado:
- Não há segredo no diff nem no histórico da branch. Procurei por token, bearer, senha, chave, string `postgres://` e hex longo em `git log -p origin/main..HEAD`, e só encontrei nomes de variável e valores de teste (`segredo-de-teste`, `do-dot-env`).
- O `.gitignore` não muda no diff: `.env` e `data/` continuam lá.
- O token vai ao curl por stdin (`--config -`), não aparece nos argumentos nem na saída, e há teste para isso.
- O `.env` é lido com `grep`, sem `source`, e há teste mostrando que `$(...)` não é executado.
- O curl roda com `--proto '=https'` e `--fail`.
- A extração passa por `unzip -t` e depois `unzip -o`, ou, sem `unzip`, por `zipfile` com `python3 -I`. Os dois descartam caminhos com `../`.
- No `auditar_pr.py`, o nome do PR passa por `fullmatch` contra `PR-\d{2,}`, o que evita `../` no caminho da pasta. A base é recusada se começar com `-`, e todos os `subprocess` usam lista, sem shell.
- `--comando-testes` executa um comando que vem da linha de comando. Isso é intencional e controlado por quem roda o auditor; não é conteúdo externo.
- Dependência nova: só `pytest>=8,<10`, do PyPI, justificada pelos testes.

## Itens do checklist não aplicáveis
- Checklist A, vazamento temporal, vazamento na validação, junções e cálculos de MAE ou €: o PR não tem atributo, modelo, validação, junção de bases nem métrica.
- Checklist A, tratamentos (descarte, truncamento, imputação): não há tratamento de dados.
- Checklist B, SQL parametrizado e conexão somente leitura com o banco: não há SQL, banco, API nem painel.
- Checklist B, entradas de API e painel: não existem. As entradas de linha de comando estão cobertas no achado 4 e nos itens conferidos acima.
- Checklist B, Docker e GitHub Actions: o diff não tem `Dockerfile` nem workflow.
- Checklist B, `.claude/agents/`: o diff não mexe nessa pasta.
- Checklist B, parada clara sem variável de ambiente: o único segredo é opcional por desenho. Sem token, o script avisa e segue sem cabeçalho. Com token inválido, o curl falha por `--fail` e o temporário é removido.

## O que não consegui verificar e por quê
- O download real a partir do Kaggle (resposta, redirecionamento para o armazenamento e se o cabeçalho `Authorization` é mantido ou descartado no redirecionamento). A revisão é estática e sem rede, e os testes usam um curl falso.
- `shellcheck` não está instalado no ambiente. O shell só foi checado com `bash -n` e pelos testes de execução com o curl falso.
- Se a definição de "agente que rodou" (um papel por arquivo de etapa: programador, verificador e qa) cobre tudo o que o processo quer. O CLAUDE.md pede uma linha por execução, e o script confere uma linha por papel. Isso bate com a tarefa ("uma linha para cada agente que rodou"), mas não detecta uma revisão do programador sem registro.
