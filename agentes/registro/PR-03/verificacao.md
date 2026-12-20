# Verificação — PR-03

Veredito: APROVADO COM RESSALVAS

Diff verificado: `git diff origin/main...claude/amazing-mendel-r5030k`, HEAD be5baad (6 commits, 13 arquivos).

Nada crítico nem alto. 2 achados médios (afirmações falsas no `resultados/FORMATO.md`) e 7 baixos. A regra de que a previsão de D só usa alvo até D-2 está correta e coberta por teste. O preço de D só entra na avaliação. O `baseline_metricas.json` se reproduz byte a byte.

O que foi rodado:
- `pytest`: 202 passaram, 3 xfail (já existentes, fora do PR).
- `PYTHONPATH=src python -m validacao.executar`: JSON idêntico ao `resultados/baseline_metricas.json` versionado. Lag 168 h: n=1.362.340, MAE 69,97 kWh. Lag 48 h: n=1.365.544, MAE 90,34 kWh. Nas linhas comuns: 69,99 contra 90,56.
- `bandit -r src/validacao`: nenhum achado (em `tests/validacao`, só 19 B101, irrelevantes). `pip-audit -r requirements.txt`: nenhuma vulnerabilidade conhecida.

## Achados

| # | Severidade | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| 1 | média | A — afirmações sem evidência | resultados/FORMATO.md:28-29 | Diz que o arquivo de preços termina "uma hora antes do alvo", deixando sem preço só "a última hora de 2023-05-31". Na verdade faltam 23 horas. | `electricity_prices.csv` termina em `forecast_date` 2023-05-30 23:00; com +1 h vira 2023-05-31 00:00 local. O alvo vai até 2023-05-31 23:00. No parquet há 2.990 linhas com `erro_eur` nulo, nas horas 1 a 23 de 2023-05-31. O JSON registra `n_sem_preco: 2990` em `geral` e em J7. O erro em euros de J7 cobre um dia a menos que o MAE em kWh. |
| 2 | média | A — afirmações sem evidência / junções | resultados/FORMATO.md:27 | Diz que ficam de fora só "os primeiros dias da série (sem lag)". Não é o que acontece: as janelas começam em 2022-04-01, sete meses depois do início da série. Saem unidades novas e lacunas ao longo de todo o período. | 5.200 linhas de alvo dentro das janelas ficam sem previsão (1.367.540 contra 1.362.340), de abr/2022 a mai/2023 (994 em abr/2023, 1.056 em mai/2023). 336 são da primeira semana de unidades novas, 600 são das 03h logo depois das trocas de horário e 4.278 vêm de unidades com lacuna (cerca de 46 linhas por dia em blocos de 7 dias). Risco: o PR-04 comparar o modelo na base inteira com uma linha de base que cobre só um subconjunto. A docstring de `src/validacao/baseline.py:18` está certa; o FORMATO.md, que é o contrato, não. |
| 3 | baixa | A — cálculos | src/validacao/metricas.py:18, src/validacao/formato.py:55-58, resultados/FORMATO.md:23 | Com preço negativo, `erro_eur` fica negativo, e `erro_eur_total`/`erro_eur_medio` são líquidos. Nem o FORMATO.md nem `validar_formato` avisam ou tratam. | 36 horas de preço ≤ 0, 29 negativas, mínimo −10,06 €/MWh (consta na H15). No parquet, 3.714 linhas com `erro_eur < 0`, somando −1.359 €; efeito de 0,009% no total de 15,2 M€. A fórmula segue a especificação (H14); falta documentar ou decidir. |
| 4 | baixa | A — afirmações sem evidência | src/validacao/baseline.py:3-5, 33-42; tests/validacao/test_validacao.py:62-65 | `data_alvo_usada` é calculada pela mesma fórmula (`datetime − lag`) que `verificar_relogio` e o teste conferem depois; só reconfirmam `lag ≥ 48`. Não auditam a fonte real da junção, apesar de a docstring dizer "para auditar o relógio". | Linha 33 calcula, linha 41 compara com D-2, teste da linha 65 refaz a mesma conta. O critério de aceite segue atendido pelo teste de intrusão `test_previsao_de_D_nao_muda_se_o_alvo_de_d_menos_1_em_diante_mudar` (linhas 69-81). |
| 5 | baixa | A — afirmações sem evidência | resultados/FORMATO.md:10; src/validacao/formato.py:36-61 | Diz que as linhas vêm ordenadas e que `validar_formato` é a "definição executável", mas `validar_formato` não confere a ordem das linhas. | Sem checagem de ordem em `formato.py`; nenhum teste verifica. `para_formato_saida` ordena (linha 32), então hoje a saída está certa. |
| 6 | baixa | A — tratamentos | src/validacao/leitura.py:3, 18 | A docstring diz que descarta as 528 linhas da troca de horário (decisão 3 / H02), mas o código usa `dropna` sem filtro: descartaria qualquer nulo. Sem guarda de contagem nem de hora/dia. | Hoje o `train.csv` tem exatamente 528 nulos; sem efeito atual. Se os dados mudarem, o descarte passa a ser silencioso. |
| 7 | baixa | A — escolha da linha de base | src/validacao/executar.py:24-35 | A escolha entre 168 h e 48 h usa as mesmas janelas em que a métrica é reportada. Sem separação entre escolha e avaliação. | Com dois candidatos e diferença grande (69,99 contra 90,56 kWh), o otimismo é desprezível. Registrado para o PR-04, que escolherá entre mais candidatos. |
| 8 | baixa | A — tratamentos | resultados/baseline_metricas.json, src/validacao/metricas.py:22-32 | A H15 propõe reportar o custo em euros com e sem a hora de 4.000 €/MWh. Essa hora está em J3 (2022-08-17 18h local) e o PR não faz o corte. | A hora soma 32.197 € de `erro_eur` em 132 linhas: 0,21% do total e 0,79% de J3. Impacto pequeno; a implicação da H15 era para a H08 e não entrou nas decisões do portão. |
| 9 | baixa | registro | agentes/registro/PR-03/tarefa.md:11, 31-32 | O registro da tarefa não é cópia fiel do pedido: o pedido dizia "F21 em hipoteses/decisoes.md", o arquivo diz `hipoteses/conciliacao.md`, e acrescenta uma seção "Hipóteses relacionadas". | A correção está certa nos fatos (F21 está em `hipoteses/conciliacao.md:41,118`), mas aparece sem nota de que houve ajuste. |

Conferido e correto, sem achado:
- O alvo usado é sempre de D-2 ou antes, com recusa de lag abaixo de 48 h (`baseline.py:21-22`).
- O preço entra só em `adicionar_erros`; `prever_lag` não recebe preço.
- A junção de preço é por `datetime` local, com guarda contra duplicata (`metricas.py:14-15`) e o +1 h da H27.
- A junção da linha de base usa a chave completa, com guarda de duplicata em `leitura.py:19-20`.
- As janelas cobrem os 12 meses, incluindo abr–set/2022 e abr–mai/2023 (F21).
- A conversão kWh × €/MWh ÷ 1000 está certa (H14) e tem teste.
- O formato tem teste de ida e volta pelo parquet e 10 tipos de arquivo estragado.
- A soma ponderada do MAE por segmento bate com o MAE geral.
- Os tipos do parquet real conferem.

## Não verificado, e por quê
- Se "alvo até D-2" vale para o dia D-2 inteiro (até 23h) às 11h de D-1: premissa da tabela do `CLAUDE.md`, sem como confirmar nos dados.
- Se `fim_treino` (`janelas.py:27-32`) será usado corretamente: nada no PR o usa além de um teste trivial; fica para o PR-04.
- Histórico de segredos: só o diff dos 6 commits do PR; sem varredura do histórico inteiro.
- Fora do diff: `data/extraido/enefit/` contém o pacote `enefit` da competição (um `.so`), com o mesmo nome de `src/enefit`, que `leitura.py:28` importa. Rodando da raiz com `PYTHONPATH=src` não há colisão; rodando de dentro de `data/extraido`, o import poderia carregar o binário externo. Nada dessa pasta foi executado.

## Cobertura do checklist

**A — Integridade dos dados e dos cálculos**

| Item | Situação | Como |
|---|---|---|
| Vazamento temporal | verificado | Código lido; teste de intrusão; achado 4. |
| Vazamento na validação | verificado | Divisão temporal sem ajuste; achado 7. |
| Junções | verificado | Chaves, duplicatas e horas da troca de horário (600 linhas das 03h ficam fora, sem duplicar); achado 2. |
| Cálculos | verificado | MAE, euros, unidades e reprodução do JSON; achado 3. |
| Afirmações sem evidência | verificado | Achados 1, 2, 4 e 5. |
| Tratamentos | verificado | Achados 6 e 8. |

**B — Segurança do código**

| Item | Situação | Como |
|---|---|---|
| Segredos | verificado | Busca por password/secret/token/api_key/postgres/neon no diff: nada. |
| `.env` e `data/` no `.gitignore` | verificado | Continuam lá, e `*.parquet` também. Nenhum dado no diff; o JSON só tem agregados. |
| SQL | não aplicável | Sem SQL nem banco. |
| Entradas da API e do painel | não aplicável | Sem API nem painel. |
| Dependências novas | verificado | `pyarrow>=15`, usada no parquet; pip-audit limpo. |
| Execução de comandos | verificado | Sem subprocess/eval/exec; bandit limpo em `src`. |
| Somente leitura no banco | não aplicável | Sem conexão com banco. |
| Caminhos | não aplicável | Só CLI local. |
| Variável de ambiente | não aplicável | O PR não usa credencial nem variável de ambiente. |
| Docker e Actions | não aplicável | O PR não mexe nisso. |
| `.claude/agents/` | não aplicável | O PR não mexe nisso. |
| pip-audit e bandit | verificado | Nenhum achado relevante. |
