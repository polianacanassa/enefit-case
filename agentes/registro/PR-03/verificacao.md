# Verificação — PR-03 (revisão 2)

Veredito: APROVADO COM RESSALVAS

Base: `git diff origin/main...claude/amazing-mendel-r5030k` (HEAD `0e68170`, `origin/main` `8470653`, após `git fetch`).
Verificação independente: não usei a verificação anterior nem a descrição do PR.

## Achados

Severidade: nenhum achado crítico, alto ou médio. Seis achados baixos.

| # | Severidade | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| 1 | baixa | A — Vazamento na validação | `src/validacao/executar.py:39`, `:44-47` | O lag escolhido (168 h contra 48 h) sai das mesmas janelas em que é avaliado. O PR declara isso (docstring `executar.py:25-28`, `resultados/FORMATO.md:45`). Na prática não pesa: são dois candidatos e o lag de 168 h ganha nas 7 janelas. | Reproduzi `janelas_vencidas = {168: 7, 48: 0}` e o MAE nas linhas comuns: 69,99 kWh contra 90,56 kWh. |
| 2 | baixa | A — Junções | `src/validacao/baseline.py:23-32` | `prever_lag` não checa chave duplicada em `alvo`. Só `ler_alvo` faz essa checagem (`leitura.py:38`), e o próprio PR diz que o PR-04 vai trocar essa leitura (`leitura.py:1`). Uma fonte com duplicatas passa a gerar previsões duplicadas, e `calcular_metricas`/`rodar` as contam sem aviso. `validar_formato` só barra isso ao gravar o parquet. | Script `/tmp/claude-0/s/447551212593/scratchpad/scripts/edge.py`: entrada com 5 linhas repetidas → 5 previsões duplicadas, sem erro. |
| 3 | baixa | A — Cálculos e robustez | `src/validacao/janelas.py:39-45`; `src/validacao/executar.py:45` | `janelas_crescentes` não confere se `fim_dados` vem depois do último corte. A janela vazia que resulta disso derruba `rodar` com um `KeyError` sem explicação, em vez de uma mensagem clara. | `janelas_crescentes(["2022-01-20"], "2022-01-10")` → `rodar` levanta `KeyError 'J1'` (mesmo script). |
| 4 | baixa | A — Afirmações / Tratamentos | `src/validacao/metricas.py:23`; `resultados/FORMATO.md:40-41` | O código cita "H15" como base para manter a hora de 4.000 €/MWh e reportar o custo com e sem ela. Em `hipoteses/resultados/H15-picos-de-preco-reais.md:32` isso consta como "Implicação proposta". `hipoteses/decisoes.md:101` só registra que a H15 foi testada, sem decisão de portão sobre o tratamento. Há rastro até o resultado, mas não até uma decisão. | Ver os trechos citados. Conferi o dado: o único preço ≥ 4.000 cai em 2022-08-17 18:00 local (com +1 h). |
| 5 | baixa | A — Afirmações | `resultados/FORMATO.md:37-39` | A frase "O efeito no total é de 0,009%" é ambígua. 0,009% é o peso das horas de preço negativo no custo líquido. A diferença entre o custo líquido e a soma com preço em módulo é o dobro, 0,018%. O número não está errado, mas a frase não diz qual dos dois é. | Recalculei: soma de `erro_eur` com preço < 0 = −1.359,40 €; total = 15.202.621,01 € → 0,0089%. Total com \|preço\| menos total líquido = 0,0179%. |
| 6 | baixa | A — Tratamentos (cobertura de teste) | `src/validacao/leitura.py:25-27`; `tests/validacao/test_validacao.py:178-188`, `:248-261` | O ramo que aceita nulos de outubro em `verificar_nulos_da_troca` não tem teste sintético. Os testes cobrem só março e os casos de rejeição. Nos dados reais o ramo funciona (aceita os nulos de 2021-10-31 e 2022-10-30), mas uma regressão nele não seria detectada sem `data/`. | Leitura dos testes; o `executar` roda nos dados reais sem erro. |

## O que verifiquei e está correto

- **Relógio D-2:** `prever_lag` recusa lag < 48 h (`baseline.py:21-22`). `data_alvo_usada` vem da linha-fonte antes do deslocamento (`baseline.py:24`), e `verificar_relogio` compara com D-2 em toda execução (`baseline.py:34`). O teste de intrusão (`test_validacao.py:68-80`) estraga todo o alvo a partir de D-1, e a previsão de D não muda. Nenhum preço, clima ou `client` entra na previsão: o preço só entra depois, em `adicionar_erros`.
- **Janelas:** 7 janelas bimestrais, de 2022-04-01 a 2023-05-31, sem sobreposição. Os meses 4 a 9 estão cobertos (F21, `hipoteses/conciliacao.md:118`) e há teste para isso (`test_validacao.py:52-53`).
- **Reprodução nos dados reais:** `PYTHONPATH=src python -m validacao.executar --saida <scratchpad>` gerou um `baseline_metricas.json` idêntico byte a byte ao versionado (`cmp`).
- **Auditoria independente do parquet gerado** (`/tmp/claude-0/s/447551212593/scratchpad/scripts/audit.py`, busca por índice e não por merge):
  - previsões de 168 h: 0 divergências em 1.362.340 linhas;
  - `real_kwh`: 0 divergências;
  - preço (+1 h sobre `forecast_date`, H27): 0 divergências;
  - 2.990 linhas sem preço, todas de 2023-05-31.
  - As contagens do `FORMATO.md` (1.367.540 / 1.362.340 / 5.200 / 1.365.544 / 2.990; 29 horas negativas, mínimo −10,06; fim dos preços em 2023-05-30 23:00) conferem.
- **Nulos (H02):** são 528, todos às 03h dos 4 dias de troca (126/134/136/132), como diz a decisão 3 de `decisoes.md`. O `train.csv` não tem chave duplicada.
- **Cálculos (H14):** `erro_eur = |erro_kwh| × €/MWh ÷ 1000` (`metricas.py:19`) está certo e é conferido de novo em `validar_formato` (`formato.py:58-61`). A junção de preço é só por `datetime`, porque o preço é nacional, e preço duplicado gera erro (`metricas.py:15-16`). O MAE ponderado por segmento bate com o geral (teste em `test_validacao.py:132-134`).
- **Formato (item 5):** as colunas, os tipos, as faixas, a chave única, a ordem e a ida e volta pelo parquet são testados (`test_validacao.py:143-175`, `:214-223`).
- **Requisito 6:** só entrou `pyarrow>=15`, que o PR usa para gravar o parquet.
- **pytest:** 209 passaram e 3 são xfail. Os xfail são do PR-01 (`tests/funcionais/test_pr01_funcional.py`, formato de `.env`), não deste PR. `tests/validacao`: 35 passaram.

## Checklist B — Segurança

- **Segredos:** procurei token, password, secret, api_key, `postgres://`, `KAGGLE_API_TOKEN=` e chaves privadas no diff e no `git log -p` do branch. Nada encontrado. Nenhum arquivo de `data/`, `.parquet` ou `.env` está versionado.
- **`.gitignore`:** o PR não mexe nele. `data/`, `.env` e `*.parquet` continuam ignorados.
- **`bandit -r src/validacao`:** nenhum achado. Em `tests/validacao`, 29 achados B101 (`assert`), esperados em pytest e sem relevância.
- **`pip-audit -r requirements.txt`:** "No known vulnerabilities found" (versões instaladas: pandas 3.0.5, pyarrow 26.0.1).
- **Dependência nova:** `pyarrow`, do projeto Apache Arrow (PyPI), justificada pelo parquet.
- **Comandos externos:** nenhum `subprocess`, `eval` ou `exec`. `--dados` e `--saida` são argumentos de CLI dados pelo operador.

## Itens do checklist não aplicáveis

- **Junções com `client`, clima, gás e `data_block_id`:** o PR só usa `train.csv` e o preço (este só na avaliação).
- **Consultas SQL e conexão com o banco em modo somente leitura:** não há banco nem SQL no diff.
- **Validação de entrada de API e de painel:** não há API nem painel no diff.
- **Caminhos vindos de entrada externa (`../`):** só há argumentos de CLI locais.
- **Parada sem variável de ambiente ou com credencial inválida:** o PR não usa credencial.
- **Docker e GitHub Actions:** não estão no diff.
- **`.claude/agents/`:** não está no diff.
- **Normalização, encoding e seleção de atributos ajustados na validação:** não há modelo nem atributos. O único ajuste é a escolha do lag (achado 1).

## O que não consegui verificar e por quê

- Se "alvo até D-2" inclui as horas de D-2 depois das 11h. Segui a tabela do `CLAUDE.md`, que diz "até D-2". Não reabri a documentação da competição.
- O `pip-audit` audita as versões que o pip resolve hoje (o `requirements.txt` só tem limites mínimos, `>=`). Versões antigas dentro desses limites não foram auditadas.
- O comportamento com dados novos que tenham hora repetida no outono: os dados atuais não têm duplicata. Isso fica a cargo da guarda de `ler_alvo` e de `validar_formato`.
