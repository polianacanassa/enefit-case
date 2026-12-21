# Evolução do processo

Registro do que o próprio processo revelou sobre si mesmo durante o case, e do que fica para melhorar.

## Rodadas de verificação demais (PR-01: 6 verificações, 5 revisões)

Observado: cada rodada trouxe achados novos ou repetidos, cada vez menos graves; correções introduziram achados novos; o QA ficou desatualizado por código alterado depois dele.

Melhorias propostas:
1. Só achado crítico ou alto devolve o PR. Médio e baixo viram lista de pendências no relatório, sem nova rodada. **Aplicada a partir do PR-02, como decisão no portão.**
2. Primeira verificação exaustiva: o verificador percorre o checklist inteiro e entrega todos os achados de uma vez, com uma seção de cobertura.
3. O programador corrige todos os achados num lote só, com um teste de regressão por achado.
4. Reverificação restrita ao diff da correção e aos testes de regressão, não ao PR inteiro.
5. Achado marcado como repetido não abre rodada nova.
6. Código congelado antes do QA; mudança de código depois do QA exige só reexecução dos testes.
7. Limite de 2 rodadas; depois disso, a decisão é humana.

## Pesquisador com pouca cobertura de consumo

O pesquisador, rodando sem diálogo e sem a fase 0, propôs poucas hipóteses sobre consumo, o alvo obrigatório. A fase 0, com direção humana, cobriu o tema. Causas candidatas e detalhes em `hipoteses/conciliacao.md`, seção Observações. Não corrigido por prazo.

## Medição de uso de IA

O contador de tokens da sessão provavelmente não inclui o consumo dos subagentes, que rodam em contexto próprio e só devolvem um resumo. Os valores registrados como medidos cobrem só a sessão principal.

## Pendências

- `scripts/auditar_pr.py`: a checagem de ordem compara posição numa lista linear de commits. Com merges na branch, o resultado depende da ordem dos pais. Correção: `git merge-base --is-ancestor` entre os commits de cada etapa.
- Definir a fonte de medição dos tokens dos subagentes.
- `.env`: aceitar `export`, linha recuada e comentário no fim da linha (hoje são xfail nos testes do QA).
- Uniformizar o formato de `escopo_linhas` (relatório usa +x −y; o CSV usa a soma).
- `scripts/auditar_pr.py`: `fora_do_codigo()` isenta da checagem de ordem qualquer `agentes/**/*.md`, inclusive `agentes/processo.md` e subpastas; limitar ao que de fato é documento de evolução (por exemplo, só `agentes/evolucao-processo.md`) e cobrir o `processo.md` com teste.
- Documentar as regras de exclusão da checagem de ordem (registro, testes do QA, `agentes/*.md`) na docstring do auditor, no `processo.md` e no `auditor.md`.
- Atualizar a contagem do PR-01 no título da primeira seção: o PR fechou com 7 verificações, 6 revisões e 3 execuções de QA.
- Incidente no PR-06: o verificador apagou um volume Docker (enefit-case_dados) que julgou ser sobra de outra sessão. Nada essencial se perdeu, mas o verificador deveria ser só leitura e não remover recursos. Proposta: proibir no prompt do verificador comandos que apagam (docker rm/volume rm, rm) e restringir Bash.
