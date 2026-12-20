# Processo padrão

Todo PR passa pelas mesmas etapas, na mesma ordem, e gera o mesmo relatório.

## Fluxo de uma hipótese

1. **Pesquisador** propõe a hipótese (`hipoteses/HNN-nome.md`, status `proposta`), sem ler a fase 0 nem hipóteses já existentes; `docs/fase-0/` só entra no repositório depois dessa entrega.
2. **Conciliação** (na primeira rodada de cada base): as hipóteses do pesquisador são comparadas com a lista da fase 0 (`docs/fase-0/`) em `hipoteses/conciliacao.md`, numa tabela com três grupos: encontrada pelos dois, só na fase 0, só pelo pesquisador. Hipóteses da fase 0 que o pesquisador não viu podem entrar na lista, marcadas com a origem.
3. **Portão da hipótese:** aprovação humana (status `aprovada`), ajuste ou descarte.
4. **Explorador** roda exatamente o teste da hipótese e registra o resultado contra o critério pré-definido (`hipoteses/resultados/HNN-nome.md`).
5. Se o resultado mudar código do projeto (tratamento, atributo, modelo), vira tarefa de PR.

## Fluxo de um PR

| # | Etapa | Responsável | Entrada | Saída |
|---|---|---|---|---|
| 1 | Implementação | programador | tarefa + hipóteses relacionadas | branch, commits, testes, PR aberto |
| 2 | Verificação | verificador | **só** diff + hipóteses + checklist | `verificacao.md` com veredito |
| 3 | Testes funcionais | qa | branch + especificação da tarefa | `qa.md` com veredito |
| 4 | Auditoria | auditor (script + relatório) | pasta do PR em `agentes/registro/` | `relatorio.md` + linha de uso de IA |
| 5 | **Portão do merge** | revisão humana | relatório + PR | merge ou devolução |

Regras:
- Se uma etapa reprovar, o PR volta para o programador. Cada volta conta como uma revisão (`#revisões`).
- A descrição do PR escrita pelo programador **não** é passada ao verificador. Ela entra no relatório só depois da verificação.
- O auditor reprova automaticamente se faltar qualquer arquivo de etapa ou se algum veredito estiver ausente.

## Estrutura do registro

```
agentes/registro/
  PR-01/
    tarefa.md
    verificacao.md
    qa.md
    relatorio.md
  uso_ia.csv
  uso_ia_execucoes.csv
```

## Relatório do PR (modelo)

```
# Relatório — PR-NN: <título>

Status: APROVADO PELO PROCESSO | REPROVADO PELO PROCESSO
Complexidade: baixa | média | alta | crítica
Detalhe da criticidade: <se houver>
Escopo: <n arquivos / +x −y linhas>
Revisões: <n>

## Etapas
| Etapa | Veredito | Resumo (1 linha) |
|---|---|---|

## Achados que pedem atenção humana
<lista com link para arquivo:linha>

## Descrição do programador
<colada aqui, depois da verificação>

## Uso de IA
<linha correspondente de uso_ia.csv>
```

## Tabela de uso de IA

**Execuções** (`agentes/registro/uso_ia_execucoes.csv`): uma linha por execução de agente, de todos os papéis e em todas as frentes. É a fonte de tudo: nenhum uso de IA fica fora dele, exploração inclusive. Espelhada numa tabela do banco.

`data, frente, agente, modelo, esforco, tokens_entrada, tokens_saida, usd, fonte, notas`

`frente` = `PR-NN`, `HNN`, `conciliacao` ou `final`. `fonte` = `medido` ou `estimado`.

**Consolidado por PR:** uma linha por PR, calculada a partir das execuções daquele PR, em `agentes/registro/uso_ia.csv`, espelhada numa tabela do banco:

`pr, tarefa_frente, status, complexidade, detalhe_criticidade, escopo_arquivos, escopo_linhas, revisoes, pct_opus_alto, pct_opus_medio, pct_sonnet, pct_haiku, usd_opus_alto, usd_opus_medio, usd_sonnet, usd_haiku, usd_total, notas`

A porcentagem se refere à parcela de tokens de cada modelo e nível de esforço no PR. A fonte do uso de IA (o que o Claude Code expõe por subagente) será definida no PR-01. Enquanto não houver medição direta, registrar como estimativa e marcar em `notas`.

## Modelos por papel

| Papel | Modelo | Esforço | Por quê |
|---|---|---|---|
| pesquisador | opus | médio | raciocínio aberto sobre hipóteses |
| explorador | sonnet | — | execução de testes já especificados |
| programador | sonnet | — | produção de código |
| verificador | opus | alto | precisa achar o que o produtor não viu |
| qa | sonnet | — | testes funcionais especificados |
| auditor | haiku | — | tarefa mecânica: rodar script e compilar relatório |
| redator | sonnet | — | escrita a partir do registro |

Verificar com um modelo diferente do que produziu reduz pontos cegos compartilhados.
