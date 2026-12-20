# QA — PR-01

Veredito: APROVADO COM RESSALVAS

Testes: `tests/funcionais/test_pr01_funcional.py` (83 passam e 3 xfail documentando achados). Suíte completa (`python3 -m pytest -q`): 164 passam e 3 xfail, nenhuma falha. Tudo em repositórios git temporários (`tmp_path`) e com curl falso: sem rede, sem dados reais. Os testes de download removem `KAGGLE_API_TOKEN` do ambiente. Base usada: `origin/main` (após `git fetch origin`).

Estado em que o QA rodou: HEAD `6a1108c` mais os testes funcionais alterados e não commitados. O auditor (`--base origin/main`) reprova agora só na ordem, o que é esperado: os testes funcionais ainda não commitados e `qa.md` anterior à `verificacao.md` da rodada 7. Depois de commitar este `qa.md`, os testes e a linha de uso de IA num commit posterior a `verificacao.md`, a checagem de ordem deve passar. Mudança desde o QA anterior: `agentes/*.md` agora fica fora do código na checagem de ordem; 11 testes novos cobrem isso (seção abaixo).

## Critérios de aceite
| Critério | Teste | Resultado |
|---|---|---|
| Auditor aprova um PR completo | `test_aprova_pr_completo` | Passou (código 0) |
| Auditor reprova PR sem `verificacao.md` | `test_reprova_sem_verificacao` | Passou (código 1) |
| Auditor reprova PR sem veredito | `test_reprova_sem_veredito_valido` (vazio, sem a palavra, veredito no meio da prosa, valor inválido, dois vereditos conflitantes); `test_reprova_veredito_reprovado` | Passou |
| Auditor reprova PR sem linha de uso de IA | `test_reprova_sem_linha_de_uso_de_ia`, `..._de_outra_frente`, `..._agente_com_nome_parecido`, `..._sem_csv_de_uso` | Passou |
| `baixar_dados.sh` sem credencial no código | `test_baixar_sem_credencial_no_codigo`, `test_env_example_sem_valor_e_env_ignorado`; token só por ambiente ou `.env`, via stdin do curl, nunca em argumentos nem na saída | Passou |
| Cabeçalho de `uso_ia.csv` com os campos do `processo.md` (escopo 3) | `test_cabecalho_do_uso_ia_csv` (confere também `uso_ia_execucoes.csv`) | Passou |
| Baixa para `data/raw/enefit.zip` e descompacta em `data/extraido/` (escopo 1) | `test_baixar_sem_token_sem_cabecalho_e_extrai` e demais com curl falso | Passou |
| Testes do auditor em `tests/` (escopo 4) | suíte completa | Passou (164 ok, 3 xfail) |

## Casos extremos
| Caso | Comportamento esperado | Obtido | Passou? |
|---|---|---|---|
| Código alterado depois da verificação | Reprova (ordem) | Reprovou | Sim |
| Código apagado depois da verificação | Reprova (ordem) | Reprovou | Sim |
| Código apagado e verificação e QA refeitos depois | Aprova | Aprovou | Sim |
| Código apagado no disco, sem commit | Reprova | Reprovou | Sim |
| Tarefa, verificação e QA no mesmo commit | Reprova | Reprovou | Sim |
| Código não commitado depois do QA | Reprova | Reprovou | Sim |
| `verificacao.md` ou `qa.md` alterado sem commit (veredito trocado) | Reprova (ordem não comprovada) | Reprovou (antes era o achado 1, corrigido) | Sim |
| `qa.md` fora do índice do Git | Reprova | Reprovou | Sim |
| Teste funcional criado junto do `qa.md` | Aprova | Aprovou | Sim |
| Teste funcional alterado/criado depois do `qa.md` | Reprova | Reprovou ("depois do qa.md") | Sim |
| Teste funcional novo não commitado | Reprova | Reprovou | Sim |
| Teste funcional apagado depois do `qa.md` | Reprova | Reprovou | Sim |
| `data/` no diff, inclusive nome com acento | Reprova e lista o caminho | Reprovou, caminho exato | Sim |
| `.env`, `.env.local`, `sub/.env` no diff | Reprova | Reprovou | Sim |
| `.env` novo e não ignorado, fora do Git | Reprova | Reprovou | Sim |
| Arquivo criado e depois apagado na branch (`data/raw/x.csv`, `.env`, `data/extraido/ação.csv`) | Reprova (o histórico vai no merge) | Reprovou, caminho listado | Sim |
| `.env.example` no diff | Permitido | Passou | Sim |
| Arquivo com acento fora de `data/` | Não reprova | Passou | Sim |
| Dado versionado na base e apagado na branch | Não reprova | Sem achado | Sim |
| Hipótese citada com status `proposta`; inexistente (H99); aprovada | Reprova; reprova; OK | Como esperado | Sim |
| Base inexistente ou vazia | Reprova sem traceback | Reprovou (código 1) | Sim |
| `--base=--output=...` (viraria opção do git) | Reprova, não grava arquivo | "base inválida", nada gravado | Sim |
| `--base --output=...` (argparse) | Código 0/1 | Código 2 (uso do argparse), sem traceback | Ressalva (achado 2) |
| Nome de PR inválido (`../x`, `PR-1`, `pr-01`, `PR-ab`) | Recusa sem traceback | Código 1 | Sim |
| PR sem pasta (PR-77) | Reprova sem traceback | Reprovou | Sim |
| Testes falhando / comando de testes inexistente | Reprova sem traceback | Reprovou | Sim |
| Auditor não altera o repositório | `git status` e HEAD iguais | Iguais | Sim |
| Download sem token (nuvem) | curl sem cabeçalho | Sem stdin/Authorization | Sim |
| Token no ambiente | Bearer por stdin, fora de argumentos e saída | Passou | Sim |
| `.env` com aspas, CRLF e linha maliciosa `$(touch ...)` | Lê sem executar | Lido, nada executado | Sim |
| `.env` com linha comentada `# KAGGLE_API_TOKEN=x` antes da real | Usa a real | Usou a real | Sim |
| `.env` com `=` dentro do valor | Valor inteiro | Inteiro | Sim |
| `.env` com `KAGGLE_API_TOKEN=` vazio, ou só comentário | Sem cabeçalho | Sem cabeçalho | Sim |
| `.env` com `export KAGGLE_API_TOKEN=abc` | Lê o token | Ignorou: segue sem cabeçalho | Não (xfail, achado 3) |
| `.env` com linha recuada | Lê o token | Ignorou | Não (xfail, achado 3) |
| `.env` com comentário na mesma linha (`abc # x`) | Token `abc` | Enviou `abc # x` no cabeçalho | Não (xfail, achado 3) |
| Ambiente x `.env` | Ambiente vence | Venceu | Sim |
| curl falha (exit 6/22) | Sem zip parcial, sem extração | Limpo | Sim |
| Resposta que não é zip (HTML de login), com e sem `unzip` | Falha; zip bom anterior preservado; nada extraído | Preservado, sem `.parcial` | Sim |
| Zip truncado (cabeçalho PK válido, corpo cortado) | Falha; zip bom preservado | Preservado | Sim |
| Sem `unzip` no PATH | Usa python3 | Extraiu | Sim |
| Zip com nome com acento; rodar duas vezes; rodar de outro diretório | Funciona | Funcionou | Sim |
| `agentes/evolucao-processo.md` commitado depois do QA | Aprova | Aprovou | Sim |
| `agentes/evolucao-processo.md` não commitado | Aprova (documento fora do código) | Aprovou | Sim |
| `scripts/*.py`, `scripts/*.sh`, `src/*.py`, `.claude/agents/x.md`, `docs/guia.md` depois do QA | Reprova (ordem) | Reprovou | Sim |
| `agentes/script.py`, `agentes/notas.txt`, `README.md` depois do QA | Reprova (só `agentes/*.md` é isento) | Reprovou | Sim |
| Documento do processo e código alterados juntos depois do QA | Reprova | Reprovou | Sim |

## Achados (relatados, não corrigidos)
1. Resolvido desde o último QA: etapa modificada e não commitada agora reprova na ordem. O xfail virou teste normal.
2. Baixa: `--base --x` (valor começando com `-` em argumento separado) sai com código 2 do argparse, fora do contrato 0/1. Sem traceback e sem efeito colateral.
3. Baixa: `scripts/baixar_dados.sh` lê o `.env` só no formato `KAGGLE_API_TOKEN=valor` na margem esquerda. `export KAGGLE_API_TOKEN=...` e linha recuada são ignorados em silêncio (segue sem cabeçalho e o download falha com erro de credencial, sem dica do motivo). Comentário na mesma linha entra no valor do token e gera cabeçalho inválido. Convém documentar o formato aceito no README ou tratar esses casos. Três xfail em `test_baixar_dot_env_variantes`.
4. Observação: `data/` ignorado e não forçado no Git não é visto pelo auditor (só conta o diff); a proteção é o `.gitignore`, que o auditor não testa. Compatível com o desenho.
5. Observação: o auditor reprova enquanto `qa.md` e os testes funcionais alterados não forem commitados depois de `verificacao.md`. Esperado; o commit do QA deve vir antes de reauditar.
6. Observação: a isenção vale para qualquer `.md` sob `agentes/`, inclusive subpastas e prompts de agentes (`agentes/**/*.md`). Se prompts de agentes forem tratados como código do processo, a regra é larga demais; compatível com o que foi decidido no portão.
