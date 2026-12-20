# Verificação — PR-03

Rodada: revisão 1 (diff `origin/main...claude/amazing-mendel-r5030k`, HEAD `e8e12f6`). Verificação feita do zero,
sobre o diff inteiro; a verificação da rodada anterior (commit `d93fddd`) não foi usada como ponto de partida.

Veredito: APROVADO COM RESSALVAS

## Achados
| # | Severidade (crítica/alta/média/baixa) | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| 1 | baixa | A — Cálculos / contrato do formato | src/validacao/formato.py:64 | A checagem de ordem usa `DataFrame.equals`, que também compara o índice. Um subconjunto já ordenado com índice que não começa em 0 (por exemplo, o arquivo filtrado por janela ou por segmento no PR-04 ou no painel) é rejeitado com a mensagem "linhas fora de ordem", que é falsa. O erro é visível, não silencioso, mas `validar_formato` é apresentado como a definição executável do formato para os consumidores. | `s = saida_valida(); validar_formato(s.iloc[5:])` levanta `ValueError: linhas fora de ordem ...`; `validar_formato(s.iloc[5:].reset_index(drop=True))` passa. |
| 2 | baixa | A — Cálculos (coerência de critério) | src/validacao/executar.py:42-44 | A escolha do lag usa o MAE nas linhas que as duas linhas de base cobrem (linhas 31-38), mas `janelas_vencidas`, apresentado como medida de robustez da escolha (docstring, linha 27; resultados/FORMATO.md:44-45), compara o MAE por janela de cada lag na sua própria cobertura (`metricas[lag]["por_janela"]`). As duas medidas têm bases diferentes. Hoje não muda nada. | Recalculei por janela nas linhas comuns: lag 168 h vence 7 de 7 (J1 75,46 contra 101,35 ... J7 105,82 contra 125,46), igual ao `janelas_vencidas` registrado. Com coberturas mais desiguais (PR-04), as duas medidas podem divergir. |
| 3 | baixa | A — Tratamentos / afirmações | src/validacao/leitura.py:3, 21-29, 37 | A docstring diz que são descartadas "528 linhas", mas o código aceita e descarta qualquer quantidade de nulos nas 03h do último domingo de março ou de outubro. Não verifica nem registra a contagem. O padrão (hora e dia) está protegido por teste; a contagem, não. | Nos dados reais são exatamente 528 (126 em 2021-10-31, 134 em 2022-03-27, 136 em 2022-10-30, 132 em 2023-03-26, conferido com script próprio), o que bate com a decisão 3. Um `train.csv` diferente, com mais nulos nessas horas, seria descartado sem aviso. |
| 4 | baixa | A — Afirmações / rastreabilidade | agentes/registro/PR-03/tarefa.md:3-5, 15 | A tarefa salva não é a transcrição literal do pedido: a citação de F21 foi trocada de `hipoteses/decisoes.md` para `hipoteses/conciliacao.md` e a seção "Hipóteses relacionadas" foi acrescentada. A mudança está declarada numa nota e o texto original pode ser recuperado por ela, mas o registro da tarefa passou a conter edição de quem implementou. | A nota da linha 3 diz isso. A correção está certa: F21 está em `hipoteses/conciliacao.md:41` e `:118`, não em `decisoes.md`. |
| 5 | baixa | A — Vazamento na validação (já declarado) | src/validacao/executar.py:24-29; resultados/FORMATO.md:43-45 | Escolha do lag e avaliação usam as mesmas 7 janelas. Com dois candidatos e vitória em 7 de 7 janelas, o otimismo é desprezível. A limitação está declarada no código e no FORMATO.md, com a indicação de que o PR-04 deve separar escolha e avaliação. Fica registrada para que o PR-04 não reaproveite o padrão. | Docstring de `rodar` e FORMATO.md:45. |

Não há achado crítico, alto nem médio.

## Verificações feitas e evidência

- **pytest:** `python -m pytest -q` deu 208 passed e 3 xfailed. Os 3 xfail são de `tests/funcionais/test_pr01_funcional.py` (PR-01), não deste PR. `tests/validacao` deu 34 passed, também com `-W error::FutureWarning`.
- **Reprodutibilidade:** `PYTHONPATH=src python -m validacao.executar --dados data/extraido --saida <scratchpad>` gera um `baseline_metricas.json` **byte a byte idêntico** ao versionado: lag 168 h com n=1.362.340 e MAE 69,969 kWh; lag 48 h com n=1.365.544 e MAE 90,342 kWh; escolhido o de 168 h.
- **Auditoria independente da saída real (script próprio, `python -I`):**
  - `previsto_kwh` recalculado por busca indexada em `train.csv` (chave + datetime − 168 h): diferença total de 0,0 e nenhuma fonte ausente. `real_kwh` também com diferença de 0,0.
  - Preço recalculado por `forecast_date + 1 h` (H27): diferença máxima de 0,0. `erro_eur` segue \|erro_kwh\| × preço ÷ 1000 (H14), também conferido por `validar_formato`.
  - Relógio: com lag ≥ 48 h no relógio de parede, a fonte é sempre de data ≤ D-2. `verificar_relogio` rodou sobre as 1,36 milhão de linhas sem falha. Os testes de intrusão (alvo de D-1 em diante trocado por 1e9) e de auditoria da linha-fonte pelo valor provam a regra com dados sintéticos.
  - Números do FORMATO.md conferidos: 1.367.540 alvos nas janelas; 5.200 sem previsão com 168 h, 402 deles porque a hora-fonte é uma das 03h de troca de horário descartadas; preços até 2023-05-30 23:00 CET; 2.990 linhas sem preço, todas em 2023-05-31; 29 horas negativas, com mínimo de −10,06; efeito líquido de 0,0089% no total; a hora de 4.000 € em 2022-08-17 às 18h local.
  - Junções: `train.csv` sem chave duplicada depois do descarte; `adicionar_erros` recusa preço com datetime duplicado (não disparou); merge `inner` pela chave completa + datetime, sem multiplicar linhas (n de saída ≤ n de alvo nas janelas, com a diferença explicada pela cobertura).
  - Janelas: 7 cortes bimestrais, de 2022-04-01 a 2023-05-31, contíguos e sem sobreposição. Cobrem abr–set de 2022 e abr–mai de 2023 (F21), e há teste.
- **bandit** (`src/validacao`): nenhum achado. Em `tests/validacao` há só B101 (uso de `assert`), esperado em pytest.
- **pip-audit** (`requirements.txt`): "No known vulnerabilities found". A única dependência nova é `pyarrow>=15` (PyPI, Apache), usada para gravar o parquet. O piso fica acima da faixa do CVE-2023-47248 (≤ 14.0.0).
- **Segredos:** busca por token/password/secret/api_key/postgres/neon/KAGGLE_/npg_ no diff e no `git log -p` do branch não achou nada. Nenhum arquivo `data/`, `.parquet` ou `.env` versionado no branch.

## Cobertura do checklist

| Item | Situação | Nota |
|---|---|---|
| A — Vazamento temporal | verificado, ok | `LAG_MINIMO_HORAS = 48` com `ValueError` abaixo disso; `data_alvo_usada` vem da linha-fonte; teste de intrusão e auditoria pelo valor; nenhum atributo (não há modelo). O preço de D entra só em `adicionar_erros`/métricas. |
| A — Vazamento na validação | verificado, ressalva | Não há ajuste nem normalização. Escolha e avaliação nas mesmas janelas, declarado (achado 5). |
| A — Junções | verificado, ok | Chaves corretas; troca de horário tratada por H02/H27; duplicatas protegidas. `data_block_id` não se aplica (não há junção com bases de D-1/D-2). |
| A — Cálculos | verificado, ressalvas | MAE e € conferidos de forma independente; unidade kWh × €/MWh ÷ 1000 correta. Achados 1 e 2. |
| A — Afirmações sem evidência | verificado, ressalvas | Todos os números do FORMATO.md conferidos nos dados reais. Achados 3 e 4. |
| A — Tratamentos | verificado, ok | Descarte dos nulos de troca de horário (decisão 3/H02); manutenção da hora de pico, com o custo sem ela (H15); alinhamento de preço (H27); preço negativo documentado. |
| B — Segredos no código e no histórico | verificado, ok | Nada encontrado. |
| B — `.env` e `data/` no `.gitignore` | verificado, ok | `.gitignore` não mudou; inclui `data/`, `.env` e `*.parquet`. |
| B — SQL parametrizado | não aplicável | Sem SQL. |
| B — Validação de entradas da API e do painel | não aplicável | Sem API nem painel. |
| B — Dependências novas | verificado, ok | `pyarrow>=15`, justificada e sem CVE conhecida. |
| B — Execução de comandos a partir de entrada | verificado, ok | Sem `subprocess`, `eval` nem `os.system`. |
| B — Usuário somente leitura no banco | não aplicável | Sem conexão com banco. |
| B — Caminhos fora da pasta esperada | não aplicável na prática | `--dados` e `--saida` são argumentos de uma CLI local operada pelo próprio usuário, sem entrada remota. |
| B — Falta de variável de ambiente ou credencial | não aplicável | O PR não usa credenciais. |
| B — Docker e GitHub Actions | não aplicável | Não foram alterados. |
| B — `.claude/agents/` | não aplicável | Não foi alterado. |
| B — pip-audit e bandit | verificado, ok | Ver acima. |

## Itens do checklist não aplicáveis
SQL parametrizado; entradas de API e painel; usuário somente leitura no banco; credenciais e variáveis de ambiente;
Docker e Actions; `.claude/agents/`. O PR não toca nenhuma dessas superfícies. Caminhos vindos de entrada: só há CLI local.

## O que não consegui verificar e por quê
- Se todo o D-2 está de fato disponível às 11h de D-1: tomei a tabela do `CLAUDE.md` como premissa, como manda o checklist. O código respeita a regra por data (lag de 48 h no relógio de parede; na semana da troca de primavera isso equivale a 47 h reais, ainda dentro de D-2).
- O comportamento com um `train.csv` diferente do baixado (por exemplo, uma versão futura com outro fim de dados): `FIM_DADOS` e os números do FORMATO.md estão fixos para a versão atual.
- O registro da rodada anterior em `agentes/registro/PR-03/verificacao.md` foi substituído por este arquivo na árvore de trabalho. A versão anterior continua no commit `d93fddd`.
