# Verificação — PR-03 (revisão 3)

Veredito: APROVADO COM RESSALVAS

HEAD verificado: `df4bf9cc6bb7089801bdf148d80366875f6bcaeb` (branch `claude/amazing-mendel-r5030k`, igual a `origin/claude/amazing-mendel-r5030k` depois de `git fetch origin`; base `origin/main` = `8470653`).
Diff: `git diff origin/main...claude/amazing-mendel-r5030k`, 19 arquivos, +5140 −0.
Referências: `agentes/registro/PR-03/tarefa.md`, `hipoteses/decisoes.md` (decisões 3 e 14, atualização H27), resultados H14, H02, H15 e H27.

Testes: `python -m pytest -q` deu 271 passed e 3 xfailed em 163 s, com `data/extraido/` presente, então os testes com dados reais do PR-03 também rodaram. Os 3 xfail são de `tests/funcionais/test_pr01_funcional.py` e não têm relação com este PR.
`bandit -r src/validacao`: nenhum achado. `bandit` nos testes do PR: só B101 (assert em teste), mais B404/B603 em `tests/funcionais/test_pr03_funcional.py:10,375` (subprocess com argv fixo, `sys.executable`, sem shell), que não são relevantes.
`pip-audit -r requirements.txt`: "No known vulnerabilities found".

## Achados
| # | Severidade | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| 1 | baixa | A, afirmações sem evidência (teste desatualizado) | `tests/funcionais/test_pr03_funcional.py:428-430` | O teste confere que o lag escolhido é o de menor `mae_kwh_nas_linhas_comuns`. O código escolhe por `mae_escolha`, que usa só as janelas J1–J4 (`src/validacao/executar.py:45`), e é esse o critério que `resultados/FORMATO.md:44-46` documenta. O teste passa só porque, nos dados reais, os dois critérios apontam para o mesmo lag. Ele não protege o critério atual: se o código voltasse a escolher em todas as janelas, o teste continuaria passando, e se os dois critérios divergissem ele falharia sem que houvesse erro. O comentário da linha 428 contradiz o código. | `baseline_metricas.json`: `mae_kwh_escolha` = 67,62 (168 h) contra 88,93 (48 h), e `mae_kwh_nas_linhas_comuns` = 69,99 contra 90,56. Os dois critérios escolhem 168 h. |
| 2 | baixa | A, cálculos (robustez da função que o PR-04 vai reutilizar) | `src/validacao/executar.py:50-53`; `src/validacao/janelas.py:44` | `janelas_vencidas` indexa `mae_janela_comum[lag][j.nome]` sem conferir se a janela tem linhas em comum. Uma janela sem fonte para algum lag, ou que cai depois do fim dos dados, derruba `rodar` com `KeyError` em vez de uma mensagem clara. Com `janelas_padrao()` isso não acontece. Além disso, `janelas_crescentes([], ...)` levanta `IndexError` em `cs[-1]`, sem mensagem. | Script em `/tmp/claude-0/s/447551212593/scratchpad/edge.py`, com série sintética de 2022-01-01 a 2022-02-28: cortes `["2022-01-01","2022-01-05","2022-02-01"]` dão `KeyError 'J1'`, porque J1 não tem fonte de 168 h. Cortes `["2022-02-01","2022-03-10"]` com fim 2022-03-20 dão `KeyError 'J2'`. |
| 3 | baixa | B, comando executado a partir de conteúdo externo | `src/validacao/leitura.py:48` | `ler_precos` importa `enefit.tratamento_precos`. O pacote baixado do Kaggle traz um pacote com o mesmo nome em `data/extraido/enefit/` (`__init__.py` e `competition.cpython-310-x86_64-linux-gnu.so`). Se `data/extraido` estiver no `sys.path` antes de `src` (por exemplo, rodando de dentro dessa pasta), `import enefit` carrega o pacote externo, binário incluído, em vez de `src/enefit`. O comando documentado (`FORMATO.md:6`, raiz do repositório, `PYTHONPATH=src`) resolve para `src/enefit`, então não há risco no uso previsto. A colisão de nomes já existe no `main`; o diff só acrescenta um ponto de importação. | `ls data/extraido/enefit` mostra o `.so`. Da raiz, `python -c "import sys; sys.path.insert(0,'src'); import enefit; print(enefit.__file__)"` resolve para `src/enefit/__init__.py`. |
| 4 | baixa | A, afirmações sem evidência | `resultados/FORMATO.md:39` | O texto diz que as horas de preço negativo "respondem por 0,009% do custo líquido". A contribuição delas é negativa (−0,0089%): elas reduzem o custo líquido. O texto omite o sinal. A segunda frase (o total em módulo seria 0,018% maior) está correta. | Recalculei com `ler_alvo` e `ler_precos`, lag 168 h e `janelas_padrao()` (script em `/tmp/claude-0/s/447551212593/scratchpad/chk.py`). Resultado: 29 horas negativas nas janelas, mínimo −10,06 €/MWh, participação −0,00894% do `erro_eur` total e excesso do total em módulo de +0,01788%. |
| 5 | baixa | A, afirmações sem evidência (registros do processo) | `agentes/registro/PR-03/relatorio.md:3,6`; `agentes/registro/PR-03/qa.md:5`; `agentes/registro/uso_ia.csv:3` | Três registros versionados no diff descrevem HEADs anteriores e não o HEAD verificado. O relatório da auditoria traz "REPROVADO PELO PROCESSO", HEAD `1deb2b1`, 17 arquivos e +4954. O QA testou o HEAD `e1c5359`. A linha consolidada em `uso_ia.csv` repete o status e o escopo antigos. O diff atual tem 19 arquivos e +5140. Isso não afeta o código, mas os três registros precisam ser refeitos (QA e auditoria) antes do portão do merge. | `git diff --stat origin/main...HEAD` mostra 19 arquivos e 5140 inserções; os registros citam 17 arquivos e 4954. |

Nenhum achado crítico, alto ou médio.

### Conferências que passaram (evidência)
- **Relógio D-2:** `prever_lag` rejeita lag menor que 48 h (`baseline.py:21-22`). `data_alvo_usada` vem da linha-fonte antes do deslocamento (`baseline.py:26`), e `verificar_relogio` roda em toda chamada (`baseline.py:36`). Há um teste de intrusão que estraga o alvo de D-1 em diante sem mudar a previsão (`tests/validacao/test_validacao.py:68-80`) e um teste com dados reais nas 7 janelas (`test_pr03_funcional.py:499-507`). Numa amostra de 2.000 previsões reais, sorteada ao acaso, o `previsto_kwh` é igual ao `target` da mesma chave 168 h antes (`chk.py`).
- **Preço só na avaliação:** os preços entram só em `adicionar_erros` (`metricas.py:9-20`), depois da previsão. O alinhamento +1 h segue a H27 (`leitura.py:46-50`, via `src/enefit/tratamento_precos.py` do `main`). A hora de 4.000 €/MWh cai em 2022-08-17 18h local, conforme a H02, a H15 e a decisão 14. O teste está em `test_pr03_funcional.py:476-479`.
- **Unidades (H14):** `erro_eur = |erro_kwh| × preço ÷ 1000` (`metricas.py:19`), e o mesmo invariante é conferido em `formato.py:58-61`.
- **H15 e decisão 14:** `erro_eur_total_sem_pico` usa `preco < 4000` (`metricas.py:35`), como diz a decisão. A hora de 1.000,07 €/MWh (2021-12-07 08:00 local) fica fora das janelas, que começam em 2022-04-01, como a decisão afirma.
- **H02:** os nulos aceitos são só os das 03h do último domingo de março e de outubro (`leitura.py:21-29`). Nos dados reais são exatamente 528, todos nas 4 datas da decisão 3 (`test_pr03_funcional.py:381-399`).
- **Junções:** há guardas de chave duplicada no alvo (`leitura.py:38-39`, `baseline.py:23-24`) e de `datetime` duplicado nos preços (`metricas.py:15-16`). A troca de horário não duplica linhas: o alvo é naive e único por chave, e os preços deslocados continuam únicos.
- **Escolha × avaliação:** a escolha usa J1–J4 e a avaliação J5–J7 (`executar.py:34-45`). O JSON versionado bate byte a byte com uma execução nova (`test_pr03_funcional.py:460-466`).
- **Cobertura:** das 5.200 linhas sem previsão de 168 h, 600 são às 03h depois das trocas de horário e 336 estão na primeira semana de unidades novas. As demais vêm de lacunas no alvo. Isso confere com `FORMATO.md:27-31`.
- **Datas dos dados:** o alvo vai de 2021-09-01 00:00 a 2023-05-31 23:00, e os preços locais de 2021-09-01 01:00 a 2023-05-31 00:00. Isso confere com `janelas.py:50-53` e `FORMATO.md:33-36`, incluindo as 2.990 linhas sem preço.

## Cobertura do checklist
| Item | Situação |
|---|---|
| A. Vazamento temporal | Conferido: sem achado (lags ≥ 48 h, `data_alvo_usada` real, teste de intrusão, dados reais). O PR não usa `client`, clima nem preço como atributo. |
| A. Vazamento na validação | Conferido: as janelas são temporais e não há ajuste nenhum (sem normalização, encoding ou modelo). A escolha do lag fica separada da avaliação. |
| A. Junções | Conferido: chaves `county, is_business, product_type, is_consumption, datetime` e guardas de duplicata. Sem achado. |
| A. Cálculos | Conferido: MAE, euros (÷ 1000), sem pico, MAE ponderado por segmento igual ao geral (teste). Achado 2 (robustez). |
| A. Afirmações sem evidência | Achados 1, 4 e 5. |
| A. Tratamentos | Descarte de nulos rastreável à decisão 3 (H02), picos mantidos pela decisão 14 (H15), alinhamento +1 h pela H27. Linhas sem fonte ficam de fora, o que está documentado e medido. |
| B. Segredos | Busquei token, password, secret, api_key, `postgres://`, `ghp_` e `KAGGLE_KEY=` no diff e no `git log -p origin/main..HEAD`. Só aparece texto de relatório que descreve a própria busca. Nenhum segredo. |
| B. `.gitignore` | `.env`, `data/`, `*.csv` (com exceção de `agentes/registro/*.csv`) e `*.parquet` continuam. O diff não versiona nada de `data/`, `.parquet` nem `.env`. |
| B. Dependências | `pyarrow>=15` (Apache, necessário para o parquet do item 5 da tarefa). `pip-audit` sem vulnerabilidade. |
| B. Comandos a partir de conteúdo externo | O subprocess do teste usa argv fixo. Achado 3 (colisão do pacote `enefit`). |
| B. Caminhos de arquivo | `--dados` e `--saida` (`executar.py:72-78`) são argumentos de linha de comando de quem opera, não entrada externa. Sem achado. |
| B. bandit e pip-audit | Rodados. Nada relevante (ver acima). |

## Itens do checklist não aplicáveis
- SQL parametrizado, usuário somente leitura no banco e conexão Neon: o PR não acessa banco.
- Validação de entradas da API ou do painel: o PR não tem API nem painel.
- Falta de variável de ambiente ou credencial inválida: o PR não usa credencial.
- Docker e GitHub Actions: o PR não mexe neles.
- `.claude/agents/`: o PR não mexe nessa pasta.

## O que não consegui verificar e por quê
- Se a decisão 14 (`hipoteses/decisoes.md`) foi de fato aprovada no portão humano. O diff mostra o texto, mas não quem decidiu.
- A fonte externa do pico de 4.000 €/MWh (regulador da Estônia): é citada na H02 e na H15. Não reabri a fonte, porque estava fora do escopo estático.
- Tokens e custo das execuções em `uso_ia_execucoes.csv`: estão marcados como estimados e não há medição para conferir.
- As 4.264 linhas restantes sem previsão de 168 h: inferi que são lacunas no alvo por exclusão. Não classifiquei uma a uma.
