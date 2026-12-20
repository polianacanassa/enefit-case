# QA — PR-01

Veredito: APROVADO COM RESSALVAS

Testes: `tests/funcionais/test_pr01_funcional.py` (51 passam, 1 xfail documentando um achado). Tudo em repositórios git temporários e com curl falso: sem rede, sem dados reais. Suíte completa (`pytest -q`) verde. Base usada: `origin/main`.

## Critérios de aceite
| Critério | Teste | Resultado |
|---|---|---|
| Auditor aprova um PR completo | `test_aprova_pr_completo` | Passou (código 0) |
| Auditor reprova PR sem `verificacao.md` | `test_reprova_sem_verificacao` | Passou (código 1) |
| Auditor reprova PR sem veredito | `test_reprova_sem_veredito_valido` (vazio, sem a palavra, veredito no meio da prosa, valor inválido, dois vereditos conflitantes); `test_reprova_veredito_reprovado` | Passou |
| Auditor reprova PR sem linha de uso de IA | `test_reprova_sem_linha_de_uso_de_ia`, `..._de_outra_frente`, `..._agente_com_nome_parecido`, `..._sem_csv_de_uso` | Passou |
| `baixar_dados.sh` sem credencial no código | `test_baixar_sem_credencial_no_codigo`, `test_env_example_sem_valor_e_env_ignorado`; token só por ambiente/`.env`, via stdin do curl, nunca em argumentos nem na saída | Passou |
| Cabeçalho de `uso_ia.csv` com os campos do `processo.md` (escopo 3) | `test_cabecalho_do_uso_ia_csv` (também confere `uso_ia_execucoes.csv`) | Passou |
| Baixa para `data/raw/enefit.zip` e descompacta em `data/extraido/` (escopo 1) | `test_baixar_sem_token_sem_cabecalho_e_extrai` e demais com curl falso | Passou |

## Casos extremos
| Caso | Comportamento esperado | Obtido | Passou? |
|---|---|---|---|
| Código alterado depois da verificação | Reprova (ordem) | Reprovou | Sim |
| Tarefa, verificação e QA no mesmo commit | Reprova | Reprovou | Sim |
| Código não commitado depois do QA | Reprova | Reprovou | Sim |
| `qa.md` com veredito trocado e não commitado | Reprova (ordem não comprovada) | Aprovou: alteração suja conta como "mais nova" | Não (xfail, ver Achados) |
| `data/` no diff, inclusive nome com acento (`ação_médio.csv`) | Reprova e lista o caminho | Reprovou, caminho exato (sem aspas/escape) | Sim |
| `.env`, `.env.local`, `sub/.env` no diff | Reprova | Reprovou | Sim |
| `.env.example` no diff | Permitido | Passou | Sim |
| Arquivo com acento fora de `data/` | Não reprova | Passou | Sim |
| Dado versionado apagado de `data/` | Não reprova | Sem achado no diff | Sim |
| Hipótese citada com status `proposta` | Reprova | Reprovou | Sim |
| Hipótese citada inexistente (H99) | Reprova | Reprovou | Sim |
| Hipótese aprovada | Checagem OK | OK | Sim |
| Base inexistente ou vazia | Reprova sem traceback | Reprovou (código 1) | Sim |
| `--base=--output=...` (vira opção do git) | Reprova, não grava arquivo | "base inválida", nada gravado | Sim |
| `--base --output=...` (argparse) | Código 0/1 | Código 2 (uso do argparse), sem traceback | Ressalva (achado 2) |
| Nome de PR inválido (`../x`, `PR-1`, `pr-01`, `PR-ab`) | Recusa sem traceback | Código 1 | Sim |
| PR sem pasta (PR-77) | Reprova sem traceback | Reprovou | Sim |
| Testes falhando / comando de testes inexistente | Reprova sem traceback | Reprovou | Sim |
| Auditor não altera o repositório | `git status` e HEAD iguais | Iguais | Sim |
| Download sem token (nuvem) | curl sem cabeçalho | Sem stdin/Authorization | Sim |
| Token no ambiente | Bearer por stdin, fora dos argumentos e da saída | Passou | Sim |
| Token no `.env` com aspas, CRLF e linha maliciosa `$(touch ...)` | Lê sem executar | Lido, nada executado | Sim |
| Ambiente x `.env` | Ambiente vence | Venceu | Sim |
| `.env` sem a variável | Segue sem cabeçalho | Seguiu | Sim |
| curl falha (exit 6/22) | Sem zip parcial, sem extração | Limpo | Sim |
| Resposta que não é zip (HTML de login) | Falha, nada extraído | Falhou | Sim |
| Sem `unzip` no PATH | Usa python3 | Extraiu | Sim |
| Zip com nome com acento; rodar duas vezes; rodar de outro diretório | Funciona | Funcionou | Sim |

## Achados (relatados, não corrigidos)
1. Média: em `scripts/auditar_pr.py`, `verificacao.md`/`qa.md` modificados e não commitados contam como a etapa mais nova e passam na ordem. Dá para trocar o veredito sem commit e ainda ser aprovado (`test_veredito_alterado_sem_commit_deveria_reprovar`, xfail). O docstring diz que ordem não comprovada não aprova.
2. Baixa: `--base --x` (valor começando com `-` em argumento separado) sai com código 2 do argparse, fora do contrato 0/1. Sem traceback e sem efeito colateral.
3. Observação: `data/` ignorado e não forçado no Git não é visto pelo auditor (`ls-files --exclude-standard`); a proteção ali é o `.gitignore`, que o auditor não testa. Compatível com o desenho (só o diff conta).
4. Observação: com `--base main` a base local está defasada neste ambiente; a auditoria foi feita com `origin/main`. Antes de este `qa.md` ser commitado, o auditor reprova por falta de `qa.md` commitado/veredito, o que é esperado.
