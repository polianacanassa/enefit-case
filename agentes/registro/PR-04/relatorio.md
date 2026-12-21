# Relatório — PR-04: Modelo de consumo e produção contra a linha de base

Status: REPROVADO PELO PROCESSO
Complexidade: alta
Detalhe da criticidade: alta: o modelo define a previsão de consumo e produção que o painel e a comparação de custo usam, e
o contrato `treinar(dados_dir, ate)` / `prever(D)` é usado pelo PR-06. A conclusão da H01 no inverno ficou contrariada pelos
números e foi reescrita como decisão mantida por prazo.
Atualização pós-rebase (HEAD 0f5d858, base origin/main 95e19ed): a linha da revisão 1 foi acrescentada (A-1 sanado) e a
branch foi rebaseada em origin/main (A-3 sanado). `scripts/auditar_pr.py PR-04 --base origin/main` agora reprova em 2 de 7
checagens: (1) ordem das etapas, porque o rebase deu o mesmo carimbo de tempo aos commits de código e de verificação
("mesmo commit ou ordem invertida"), e o commit 0f5d858 (requirements, só resolução de conflito) vem depois do QA;
(2) testes, 4 falhas em `tests/funcionais/test_pr05_funcional.py` por `matplotlib` ausente neste ambiente (não é do PR-04).
`pytest -q --ignore=tests/funcionais`: passou (sem os funcionais lentos). Código do PR-04 inalterado pelo rebase
(`git diff 1338e4b HEAD` em src/modelo, src/validacao, tests/modelo, docs/modelo.md, resultados: vazio).
Veredito: segue REPROVADO PELO PROCESSO até decisão humana sobre a ordem (carimbos) e sobre o ambiente.
Motivo da reprovação: o script `scripts/auditar_pr.py` aprovou nas duas bases (7 checagens OK), mas a regra do
`processo.md` ("agente que rodou sem linha em uso_ia_execucoes.csv") reprova a revisão 1 do programador sem linha (achado A-1).
Escopo: 28 arquivos / +3506 −12 (`git diff --shortstat origin/main...HEAD`; HEAD 1338e4b; base origin/main 95e19ed)
Revisões: 1 (volta ao programador depois da verificação inicial, com ressalvas)

## Etapas
| Etapa | Veredito | Resumo (1 linha) |
|---|---|---|
| Tarefa (programador, tarefa.md) | sem veredito (etapa de entrada) | tarefa salva em 74864ee; mudança de contrato registrada em tarefa.md (ec3a389). |
| Verificação (verificacao.md) | APROVADO COM RESSALVAS | Rodada inicial (30d029e) e verificação da revisão 1 (cafaec8), somadas: 1 alta, 4 médias e 12 baixas (ver seção de achados). |
| QA (qa.md) | APROVADO COM RESSALVAS | QA do delta da revisão 1 (1338e4b): 19 testes funcionais; R1-2 confirmado; Q1 e Q2 baixas. Sem QA da implementação inicial (achado A-5). |
| Auditoria (esta) | REPROVADO PELO PROCESSO | Após o rebase: linha da revisão 1 acrescentada; script reprova ordem (carimbos iguais pelo rebase) e testes (matplotlib ausente no ambiente). |

## Achados que pedem atenção humana

Lista integral. Os itens A-n são do auditor; os demais são copiados dos registros (verificacao.md e qa.md) sem alteração de texto.

### A. Achados do auditor

- **A-1 (reprova o PR pela regra de uso de IA).** A revisão 1 do programador não tem linha em
  `agentes/registro/uso_ia_execucoes.csv`. Os commits `b441db6` (prever(D) com a foto de D-2 e formato com nulos),
  `2684b84` (conclusão da H01 reescrita) e `ec3a389` (tarefa.md, `lightgbm==4.7.0`, decisões 11 e 15) são alterações de
  código e registro feitas depois da verificação inicial. A única linha de programador com frente PR-04 é a da
  implementação (`agentes/registro/uso_ia_execucoes.csv:175`). O `processo.md` manda reprovar o PR quando um agente que
  rodou não tem linha. Se essas correções foram feitas na sessão principal, a conclusão é a mesma: a execução também
  precisa de linha (há precedente, a linha `sessao principal` do PR-03). O auditor não criou a linha.
- **A-2 (limitação do script).** `scripts/auditar_pr.py` aprovou a checagem 7 (`Linha de uso de IA para cada agente do PR`),
  mas ela exige só uma linha por tipo de agente, não uma linha por execução. Por isso não pegou o A-1. Não corrigido aqui.
- **A-3 (branch atrás da base).** `origin/main` está em `95e19ed` (merge do PR #9, PR-05, e do PR #10, PR-06). A branch
  `claude/compassionate-dirac-8j0pcq` não contém `origin/main` (`git merge-base --is-ancestor origin/main HEAD` falha).
  O auditor comparou com `origin/main` como pedido. O merge vai exigir atualizar a branch com a base; os registros
  compartilhados (`agentes/registro/uso_ia.csv`, `uso_ia_execucoes.csv`, `requirements.txt`, `hipoteses/decisoes.md`)
  podem conflitar. Não verifiquei esses conflitos.
- **A-4 (descrição do PR desatualizada).** A descrição colada abaixo foi escrita antes das correções e da reverificação.
  Divergências com os registros:
  1. "Sobre a H01, a correção de fuso não melhora este modelo e a diferença fica abaixo do ruído da semente (0,72 kWh)."
     Os registros dizem outra coisa. No inverno, a diferença é +0,275 kWh (IC 95% por dia de +0,09 a +0,45, sem zero), e
     a conclusão foi reescrita (decisão 16, `docs/modelo.md`). No total, a comparação é inconclusiva. Ver também o achado 1 e R1-1.
  2. "`lightgbm>=4.3,<5`, 4.7.0 testada" (Dependências). O `requirements.txt` agora fixa `lightgbm==4.7.0` (achado 9).
  3. "`prever(D)` ... no formato de `previsoes_baseline.parquet`" sem menção a nulos. Agora `real_kwh` e `erro_kwh` podem ser
     nulos em dia sem alvo, e `validar_formato` aceita isso, inclusive nos arquivos de avaliação (achado 2 e R1-2, não citados).
  4. "Não foi rodado o modelo de inverno com e sem a truncagem de neve (decisão 15)" como risco. Agora a decisão 15 foi
     dispensada por prazo (decisão 17) e continua pendência; a descrição não diz isso.
  5. "Modelo único (H22 e pesos por preço da H23 fora do escopo)" apresentado como decisão tomada. A decisão 11 continua
     aberta (decisão 17; `docs/modelo.md:190-191`).
  6. "497 passed, 3 xfailed" (Como testar). É a contagem da verificação inicial, antes da revisão 1. A coleta atual do HEAD
     mostra 528 itens (`pytest --co`). O script não grava a contagem final; não confirmei a diferença.
- **A-5 (escopo do QA).** `qa.md` cobre só o delta da revisão 1 (`312afbe..HEAD`). Não há QA registrado da implementação
  inicial, e a suíte inteira não foi coberta por QA. A verificação da revisão 1 rodou 302 testes, não a suíte inteira.
  O script rodou a suíte inteira e aprovou, mas sem contagem registrada. O usuário decidiu rodar o auditor com esse
  escopo (contexto desta auditoria); registro aqui para o portão.
- **A-6 (teste fixa comportamento apontado como defeito).** `tests/funcionais/test_pr04_funcional.py`,
  `test_ponto_fraco_r1_2_gravar_aceita_alvo_nulo`, passa porque documenta o comportamento atual do R1-2. Deverá ser
  invertido quando o R1-2 for corrigido.
- **A-7 (decisões pendentes que aparecem no PR).** Decisão 11 (modelo único contra separados) e decisão 15 (truncagem de
  neve) seguem pendentes, como o usuário registrou. Não são reprovação do processo.

### B. Achados da verificação inicial (`verificacao.md`, seção Achados)

| # | Severidade (crítica/alta/média/baixa) | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| 1 | alta | A — afirmações sem evidência | docs/modelo.md:8-9, 155-157, 161 | A conclusão da comparação obrigatória da H01 ("não melhora", "sem efeito mensurável", "abaixo do ruído da semente", "a decisão é neutra") é contrariada pelos números do próprio PR no inverno, a única estação em que a correção muda as horas. A "régua" de ruído (0,72 kWh) é a diferença **geral** entre as sementes 42 e 43. No inverno, a troca de semente muda o MAE em 0,005 kWh, e a H01 muda 0,275 kWh (55 vezes mais), com IC 95% por dia de +0,09 a +0,45, que exclui zero. Pelo JSON, a leitura sustentada é: no inverno, o modelo **com** a correção fica pior por uma margem pequena e mensurável; no total, a diferença é inconclusiva. Como esse resultado vai ao portão para a decisão 1, a conclusão escrita precisa refletir o inverno. | `modelo_metricas.json` → `variantes.*.por_estacao.inverno.mae_kwh`: com correção 33,372; sem correção 33,097; semente 43: 33,367. `h01_so_inverno`: diferença +0,2766, ic95 [0,0932; 0,4549], 90 dias. `ruido_da_semente` (geral): 0,7198. Por estação, a diferença entre as sementes é de 1,40 na primavera, 0,23 no verão, 0,80 no outono e 0,005 no inverno: o ruído está fora do inverno. |
| 2 | média | A — cálculos e contrato de saída | src/modelo/modelo.py:113-118, 142-146; docs/modelo.md:37-38, 179 | `prever(D)` não devolve o formato de `previsoes_baseline.parquet`, que a tarefa exige (item 4). O formato não aceita nulo em `real_kwh` nem em `erro_kwh` (`validacao/formato.py:54-55`) e exclui linhas sem par ("Linhas sem previsão ficam de fora", `resultados/FORMATO.md`). Há dois casos. (a) Em produção, sem alvo de D, todas as linhas saem com `real_kwh` e `erro_kwh` nulos. (b) Na avaliação, a grade usa a união de **todos** os segmentos que já apareceram em fotos do cliente até D-2 (`drop_duplicates` sobre todo o histórico), e não a foto de D-2 como dizem a docstring (linha 113) e `docs/modelo.md:179`. Com isso, entram segmentos sem alvo em D. O teste `test_a_grade_do_dia_cobre_todas_as_linhas_do_alvo` só confere um sentido (alvo ⊂ grade), e os testes sintéticos usam grade igual ao alvo, por isso não pegam o problema. `docs/modelo.md:37-38` documenta os nulos, o que contradiz `FORMATO.md`. | Script em bases sintéticas, sem alvo para 2022-04-10: 96/96 linhas com `real_kwh` nulo; `validar_formato` → "previsto, real e erro em kWh não aceitam nulo". Dados reais, `prever("2022-04-01")` com o modelo até 2022-03-30: 48 linhas nulas (condado 7, is_business 0, product_type 2) e `validar_formato` falha. Nas janelas (2022-04-01 a 2023-05-31), a grade tem 32.826 linhas sem alvo em 338 dos 426 dias. `resultados/previsoes_modelo.parquet` não é afetado, porque a avaliação em massa usa as linhas do alvo como grade. |
| 3 | média | A — tratamentos rastreáveis a decisão | docs/modelo.md:174-176 | A decisão 15 (decisoes.md:125-131) manda o PR-04 "rodar o modelo de inverno com e sem a truncagem" do `snowfall` e da `total_precipitation` previstos. Não foi feito. O documento registra a pendência e a justifica por inferência (neve = 0,1% do ganho), mas a truncagem também afeta `prev_total_precipitation` e `prev_snowfall`, atributos do modelo que não passam pela neve acumulada. A obrigação da decisão fica aberta e precisa de decisão no portão (cumprir ou dispensar). | decisoes.md:125 ("o PR-04 confirma rodando o modelo com e sem a truncagem") e :131 ("O PR-04 deve rodar o modelo de inverno com e sem ela"). `atributos.py:44-47` inclui `snowfall` e `total_precipitation` previstos como atributos diretos. |
| 4 | baixa | A — afirmações sem evidência | docs/modelo.md:4; src/modelo/modelo.py:1 | O PR atribui à decisão 11 a regra "modelos separados ficam para a H22". A decisão 11 diz o contrário: "A escolha entre modelo único e modelos separados será decidida no **PR-04, com capacidade igual**". Quem tirou H22 do escopo foi a tarefa, não a decisão. Assim, a decisão 11 continua sem resolução, e `docs/modelo.md:177` não registra isso como pendência. | hipoteses/decisoes.md:91-93; tarefa.md:29 ("Fora do escopo: Modelos separados (H22)"). |
| 5 | baixa | A — afirmações sem evidência | docs/modelo.md:164-168 | A decisão 12 pede validar a base 10 contra 15 °C "fora da amostra". A sensibilidade da H24 foi feita em fev–mai/2023 (H24, linhas 15-20), período que está dentro de J6–J7 da comparação do PR-04, e o documento não aponta a sobreposição. Além disso, "no sentido da decisão 12" vale só no total: nas estações frias, onde graus-dia importam, a base 10 tem MAE menor (inverno 33,313 contra 33,372; outono 38,258 contra 38,296). A vantagem da base 15 vem da primavera e do verão, onde o ruído da semente é maior (1,40 e 0,23). A conclusão "inconclusivo" se mantém, mas a frase aponta um sentido que os dados por estação não mostram. | `hipoteses/resultados/H24-consumo-temperatura-nao-linear.md:15-20`; `modelo_metricas.json` → `variantes.graus_dia_base_10.por_estacao`. |
| 6 | baixa | A — junções e tratamentos | src/modelo/atributos.py:136-138, 156-157 | O comentário diz "só a primeira ocorrência da hora local", mas `~p["hora_repetida"]` descarta **as duas** ocorrências: `hora_repetida` é True nas duas (`dados/tratamento.py:35`, `dados/clima.py:78`). Efeito: as agregações diárias previstas (`prev_temp_media_dia`, `prev_temp_min_dia`, `prev_rad_total_dia`) dos dias de troca de outono usam 23 h, e `hist_*_lag48h` fica nulo às 03h dois dias depois. O alvo das 03h desses dias já foi descartado (H02), então não há linha de alvo sem previsão. O efeito é pequeno, mas o comentário descreve outro tratamento. | `dados/tratamento.py:34-35`: `transform("size") > 1` marca as duas linhas. `dados/clima.py:78` faz o mesmo na tabela por condado. |
| 7 | baixa | A — afirmações sem evidência | docs/modelo.md:56-59 | O documento afirma que o teste com dados reais troca por lixo "alvo de D-1 em diante, histórico depois do corte, rodadas de previsão de D em diante, fotos do cliente, neve". O teste real só envenena o alvo. Nas outras bases ele compara as bases completas com o recorte de `disponivel_para`. O envenenamento de todas as bases existe só no teste sintético (`test_atributos.py:82-97`). A comparação com o recorte também prova a propriedade; o problema é a descrição do teste. | tests/modelo/test_modelo_integracao.py:212-214 (só `envenenado["alvo"]`). |
| 8 | baixa | A — afirmações sem evidência (rastreabilidade) | src/modelo/modelo.py:3-10; docs/modelo.md:27-35 | A interface implementada é `treinar(dados_dir, ate)`, com `ate` obrigatório e citação do "contrato do PR-06". A tarefa registrada pede `treinar()` (tarefa.md:17), e nada em `agentes/registro/PR-04/` registra a mudança de contrato. A mudança é coerente com o relógio dos dados e tem teste (`test_treinar_exige_o_corte_ate`, `test_o_treino_nunca_usa_alvo_posterior_ao_corte`), mas só se explica com informação externa ao PR. | tarefa.md:17 contra modelo.py:3-5. |
| 9 | baixa | A — cálculos (reprodutibilidade) | requirements.txt:12 | `lightgbm>=4.3,<5`, mas a reprodutibilidade bit a bit é afirmada só para a 4.7.0 (docs/modelo.md:80). Outra versão menor pode mudar as árvores e os números de `modelo_metricas.json`. O critério de aceite "números reproduzíveis com semente fixa" depende da versão exata. | docs/modelo.md:80 ("LightGBM 4.7.0"); requirements.txt:11-12. |
| 10 | baixa | A — afirmações sem evidência | tests/modelo/test_modelo_integracao.py:243-255 | Os testes dos critérios de aceite "supera a linha de base" e "erro em euros documentado" leem o JSON versionado e não recalculam nada. Uma regressão no código passaria enquanto o JSON não fosse regerado. Mitigação: reproduzi bit a bit um dia real (2022-10-01) e o `modelo_escolha.json`, então o artefato atual é coerente com o código. | Os dois testes só fazem `json.loads(METRICAS...)`. |
| 11 | baixa | B — entradas da API (preparação para o PR-06) | src/modelo/modelo.py:53, 63, 87-88, 128-131 | `prever(D)` sem argumentos usa o estado global `_ULTIMO`, e o `Modelo` guarda as bases completas, com alvo posterior a `ate` e preços. O relógio é respeitado porque `prever` recorta com `disponivel_para` (testado). Numa API com várias requisições, porém, o estado global é compartilhado entre chamadas, e `prever` não valida o tipo nem o intervalo de `dia` (data fora do período dos dados produz grade vazia ou atributos nulos sem erro claro). Não há API neste PR. Fica registrado para o PR-06. | modelo.py:121-141: nenhuma validação de `dia` além do `ValueError` de corte. |

### C. Achados da verificação da revisão 1 (`verificacao.md`, seção Achados do delta)

| # | Severidade | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| R1-1 | média | A — afirmações sem evidência | docs/modelo.md:9, 157-158; hipoteses/decisoes.md:139 | "O inverno é a única estação em que a correção desloca as horas" é falso. A correção desloca o rótulo em todo o horário padrão (UTC+2), de 30/10/2022 a 25/03/2023: 32 dias do outono e 25 da primavera, além dos 90 do inverno. 57 dos 147 dias deslocados (39%) ficam fora do inverno. **O erro vem do meu achado 1 original**, que usou a mesma frase. A direção da conclusão do inverno se mantém, e no outono (+0,018) e na primavera (+0,037) a correção também fica levemente pior. Mesmo assim, a fatia que tem informação é o período de horário padrão, não a estação meteorológica. A frase está na decisão 16, que é registro do portão, e orienta a revisão pendente (evolucao-processo.md:35 manda "comparar por estação"). | `src/dados/tratamento.py:92`: "No horário padrão (UTC+2) a hora local é o rótulo menos 1 h; no verão (UTC+3) é igual ao rótulo." `src/modelo/avaliar.py:33-37`: inverno = dez–fev. `Europe/Tallinn`: UTC+2 em jan–mar e nov–dez. `modelo_metricas.json`, `por_estacao`, com contra sem correção: outono 38,296 contra 38,278; primavera 63,606 contra 63,568. |
| R1-2 | média | A — vazamento na validação / cálculos (salvaguarda) | src/validacao/formato.py:54-65; src/validacao/formato.py:73-75 (`gravar`); src/validacao/executar.py:85; src/modelo/avaliar.py:149 | A tolerância a nulos em `real_kwh` e `erro_kwh` não depende do contexto. `gravar()`, que grava `previsoes_baseline.parquet` e `previsoes_modelo.parquet`, passa a aceitar linhas de avaliação sem alvo. Era exatamente o defeito que a regra antiga pegava, por exemplo numa junção que perde o alvo. Nesse caso, as métricas não acusam nada: `.mean()` ignora o nulo no MAE, e `n_sem_preco` (avaliar.py:69; validacao/metricas.py:36) conta essas linhas como "sem preço". `resultados/FORMATO.md:56` afirma que os arquivos de avaliação não têm nulo nesses campos, mas nada no código garante isso. `docs/modelo.md:40` diz que o validador aceita nulos "só nessa situação" (dia sem alvo), mas o validador não tem como saber disso. Hoje não há dano, porque os dois arquivos atuais têm 0 nulos e a avaliação em massa usa as linhas do alvo como grade. A salvaguarda, porém, se perdeu. | Script com `python -I` (scratchpad/formato_check.py): 1.000 linhas de `previsoes_modelo.parquet`, 300 delas com `real_kwh`, `erro_kwh` e `erro_eur` nulos. `validar_formato` e `gravar` aceitam o arquivo; o MAE muda de 28,574 para 29,757 sem erro, e `n_sem_preco` passa a contar 300. Não há teste de que um arquivo de avaliação com alvo nulo seja recusado. |
| R1-3 | baixa | A — afirmações sem evidência | resultados/FORMATO.md:21; docs/modelo.md:39-40; src/modelo/modelo.py:133-134 | "Nulo só em previsão de dia sem alvo" descreve um caso por dia, mas os nulos acontecem por linha. Num dia **com** alvo, um segmento da foto de D-2 que não tem alvo em D sai com `real_kwh` e `erro_kwh` nulos, misturado às linhas preenchidas. Isso é coerente com a grade da foto, mas o contrato escrito não descreve esse caso. | Dados reais, janelas de 2022-04-01 a 2023-05-31: 40 segmentos-dia da foto de D-2 sem alvo em D, em 36 dias (por exemplo, condado 7, is_business 0, product_type 2 em 2022-05-01 e 2022-05-02). |
| R1-4 | baixa | A — afirmações sem evidência (teste) | tests/modelo/test_modelo_integracao.py:71 | `assert len(sem) >= len(com)` é uma tautologia. A grade não depende do alvo, então os dois comprimentos são sempre iguais. O comentário ("a grade da foto prevê também segmentos sem alvo no dia") afirma algo que o teste não verifica. Ele não confere que `com` tem linhas nulas quando há segmento da foto sem alvo. | `modelo.py:146-151`: a grade vem de `disp` (sem uso do alvo de D), e o alvo entra só num `merge how="left"`. |
| R1-5 | baixa | A — afirmações sem evidência | docs/modelo.md:219-220 | Os "180 segmentos-dia em 49 dias" incluem 122 segmentos-dia de 2021-09-01 e 2021-09-02. Nesses dias não há nenhuma foto de D-2, e `prever` para com `ValueError`: não é um caso de "segmento que fica sem previsão". Os segmentos novos de fato são 58 segmentos-dia em 47 dias no período todo e 36 em 35 dias (1.728 linhas do alvo) nas janelas de avaliação. | Script `python -I` (scratchpad/grade_check2.py): 58 + 122 = 180 e 47 + 2 = 49. |
| R1-6 | baixa | A — afirmações sem evidência | docs/modelo.md:4; src/modelo/modelo.py:1; requirements.txt:8 | O achado 4 foi tratado como pendência, mas a atribuição errada continua: "decisão 11: modelos separados ficam para a H22" e "LightGBM único [...] decisão 11". Agora o documento se contradiz, porque a seção 6 (docs/modelo.md:190-191) e a decisão 17 dizem que a decisão 11 continua aberta. | grep "decisão 11" nos três arquivos. |

### D. Achados do QA do delta da revisão 1 (`qa.md`)

| # | Severidade | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| R1-2 (confirmado) | média | `gravar()` e `validar_formato` aceitam arquivo de avaliação com `real_kwh`, `erro_kwh` e `erro_eur` nulos. A validação não distingue produção de avaliação. Apenas relato, sem correção. | `test_ponto_fraco_r1_2_gravar_aceita_alvo_nulo` (passa porque documenta o comportamento atual; deve ser invertido quando for corrigido) |
| Q1 | baixa | Nos dados reais não existe dia "sem alvo além do fim": a foto de clientes termina em 2023-05-29 e os preços em 2023-05-31 00h. A previsão sem alvo só é testável cortando o alvo de um dia que o tem. Os preços de D além do fim não existem, então `erro_eur` seria nulo de qualquer modo. | `test_alem_do_fim_dos_dados` |
| Q2 | baixa | `prever` recusa o modelo com `ate` > D-2 com mensagem correta ("só vale alvo até"), mas o modelo global `_ULTIMO` é usado por padrão; quem chama `prever` sem `modelo` depende do último `treinar` feito. O contrato está documentado, apenas observação. | `modelo.py` (`_ULTIMO`) |

Pendências registradas pela verificação (não reprovam): ver `agentes/evolucao-processo.md` e a seção 6 de `docs/modelo.md`.

## Portão do merge — exceção registrada

- Checagem de ordem reprovada por efeito do rebase (commits com o mesmo carimbo de tempo), limitação conhecida do auditor, registrada em `agentes/evolucao-processo.md`. Ordem real: verificação, correção, reverificação, QA, auditor, rebase. O commit que removeu a linha duplicada do `requirements.txt` é posterior ao QA e não altera código.
- Checagem de testes: as 4 falhas são de `tests/funcionais/test_pr05_funcional.py` (PR-05), por `matplotlib` ausente no ambiente. `tests/modelo` passou (`pytest -q --ignore=tests/funcionais`). As falhas foram vistas na rodada anterior ao `pip install -r requirements.txt`; a nova rodada do auditor foi interrompida e não foi concluída, então o resultado do auditor depois da instalação não está registrado.
- Merge autorizado pela responsável no portão, com essa exceção.

## Descrição do programador
Colada da descrição do PR #11 (`gh api repos/polianacanassa/enefit-case/pulls/11 --jq .body`), sem alteração. Divergências com os registros: ver A-4.

## Objetivo
Modelo de consumo e produção contra a linha de base do PR-03, com erro em euros (tarefa em `agentes/registro/PR-04/tarefa.md`).

## O que mudou
- `src/modelo/`: LightGBM único com `is_consumption` como atributo. Interface do PR-06: `treinar(dados_dir, ate)` (com `ate` = D-2; o alvo posterior é descartado) e `prever(D)` no formato de `previsoes_baseline.parquet`.
- Atributos dentro do relógio dos dados: lags do alvo de no mínimo 48 h, capacidade e número de pontos (H10), clima previsto de D com radiação também no consumo (H16), graus-dia com base 15 °C, feriado (H11), neve (H04), posição do sol. O preço nunca é atributo.
- `src/modelo/avaliar.py`: avaliação nas 7 janelas do PR-03, em kWh e em euros (|erro| × preço do dia seguinte ÷ 1000, H14), com a comparação da H01 (com e sem correção de fuso), uma segunda semente para medir o ruído e graus-dia base 10 contra 15.
- `src/modelo/escolher.py`: perda e número de árvores escolhidos fora das janelas de avaliação (treino até 2022-01-29, validação em fev–mar/2022).
- `src/validacao/`: `executar` lê a saída de `src/dados/` (a linha de base gerada assim é idêntica à versionada); a pasta de CSV brutos ainda é aceita.
- `docs/modelo.md`, `resultados/modelo_metricas.json`, `modelo_escolha.json`, `modelo_importancia.json` (agregados) e testes em `tests/modelo/`.

Resultado nas mesmas 1.362.340 linhas da linha de base: MAE 49,28 contra 69,97 kWh (−29,6%); erro em euros 10,92 mi contra 15,20 mi (−28,2%). O modelo vence em todas as janelas, nas duas séries e nas quatro estações do ano. Sobre a H01, a correção de fuso não melhora este modelo e a diferença fica abaixo do ruído da semente (0,72 kWh).

## Decisões e alternativas descartadas
- Perda L2 com 600 árvores (L1 e Huber testadas na validação fora das janelas); demais parâmetros fixos, sem ajuste na avaliação.
- Modelo único (H22 e pesos por preço da H23 fora do escopo).
- `treinar` sem valor padrão para `ate`: não existe "treinar com tudo".
- "Por estação" foi lido como estação do ano.

## Como testar localmente
```bash
pip install -r requirements.txt
PYTHONPATH=src python -m dados.pipeline --entrada data/extraido --saida data/processado
PYTHONPATH=src python -m validacao.executar --dados data/processado --saida resultados
PYTHONPATH=src python -m modelo.avaliar --dados data/processado --saida resultados   # ≈14 min
python -m pytest -q   # 497 passed, 3 xfailed
```

## Riscos conhecidos
- O preço do dia seguinte é só uma aproximação do custo do erro; o preço de desbalanço não está nos dados.
- Uma semente por variante: o ruído da semente (0,72 kWh) é maior que os efeitos da H01 e da base dos graus-dia.
- Não foi rodado o modelo de inverno com e sem a truncagem de neve (decisão 15 de `hipoteses/decisoes.md`).
- `prever(D)` guarda o último modelo treinado em estado do módulo.

## Código de terceiros (com links)
Nenhum código copiado. Dependência nova: [LightGBM](https://github.com/microsoft/LightGBM) (`lightgbm>=4.3,<5`, 4.7.0 testada), a biblioteca pedida na tarefa.

## Notas para próximas tarefas
- Rodar várias sementes por variante antes de decidir qualquer comparação pequena.
- Medir o efeito da truncagem de neve no modelo de inverno.
- Modelos separados (H22) e pesos por preço (H23).

---
_Generated by [Claude Code](https://claude.ai/code)_

## Uso de IA
Linha consolidada em `agentes/registro/uso_ia.csv` (PR-04). Execuções em `agentes/registro/uso_ia_execucoes.csv`.

```
PR-04,PR-04,REPROVADO PELO PROCESSO,alta,"alta: define a previsao de consumo e producao usada pelo painel e pela comparacao de custo; contrato treinar(dados_dir, ate) e prever(D) usado pelo PR-06; conclusao da H01 no inverno contrariada e reescrita como decisao por prazo",28,3518,1,,,,,,,,,,"Consolidado de uso_ia_execucoes.csv (frente PR-04), auditoria de 2026-12-21, HEAD 1338e4b, base origin/main 95e19ed. Status: scripts/auditar_pr.py APROVOU nas duas bases (7 checagens OK), mas o auditor reprova pela regra de linha de uso de IA: a revisao 1 do programador (commits b441db6, 2684b84, ec3a389) nao tem linha em uso_ia_execucoes.csv (achado A-1 do relatorio). Execucoes registradas: programador 1 (implementacao), verificador 2 (inicial e revisao 1), qa 1 (delta da revisao 1), auditor 1 (esta). escopo = git diff --shortstat origin/main...HEAD: 28 arquivos, 3506 insercoes, 12 delecoes; escopo_linhas = 3518. revisoes = 1 volta ao programador (depois da verificacao inicial, com ressalvas). A branch nao contem origin/main (PR #9 e #10 mergeados depois). Tokens e usd nao medidos em nenhuma execucao: fonte estimado; pct_* e usd_* vazios. Decisoes 11 e 15 seguem pendentes; QA cobre so o delta da revisao 1."
```
