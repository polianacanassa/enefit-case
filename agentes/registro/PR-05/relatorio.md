# Relatório — PR-05: Análises de negócio

Status: REPROVADO PELO PROCESSO
Complexidade: baixa
Detalhe da criticidade: sem criticidade alta. São análises descritivas e figuras, sem atributo, modelo, banco ou API, só com agregados. Classificação do auditor pelo escopo; o processo.md não define critérios de complexidade.
Escopo: 22 arquivos / +879 −2 linhas (881 no total; `git diff --shortstat origin/main...HEAD`)
Revisões: 1 (correção dos achados da verificação; a própria verificação chama o delta de "revisão 2")

Motivo da reprovação: `scripts/auditar_pr.py PR-05` reprovou a checagem "Etapas e código na ordem do processo": `verificacao.md` não vem depois de código do PR. Detalhe em "Achados que pedem atenção humana", item 1. As outras seis checagens passaram.

## Etapas
| Etapa | Veredito | Resumo (1 linha) |
|---|---|---|
| Tarefa (programador) | sem veredito (etapa de entrada) | `agentes/registro/PR-05/tarefa.md` salvo em b70ea13, antes da implementação |
| Implementação e correções (programador) | sem veredito (etapa de produção) | 4ddc9e4 a 898d501 (implementação); c5060d9 a b85ad0c (correção dos achados e das baixas N1 a N4) |
| Verificação (verificador) | APROVADO COM RESSALVAS | d67b45d. pytest 468 ok, 22 pulados, 3 xfail; JSON e figuras reproduzidos; 12 achados (5 médias, 7 baixas) |
| Reverificação do delta (verificador) | APROVADO COM RESSALVAS | d1b00b5. Achados 1 a 4 e 6 a 12 resolvidos; achado 5 parcial; 4 baixas novas (N1 a N4) |
| QA (qa) | APROVADO COM RESSALVAS | b56ed03. 6 números conferidos; execução ponta a ponta com dados reais; 8 casos extremos; 18 testes funcionais novos; 4 baixas |
| Auditoria (auditor, script) | REPROVADO PELO PROCESSO | Falha em "Etapas e código na ordem do processo"; as demais 6 checagens OK |
| Portão do merge (revisão humana) | pendente | Não aprovado pelo auditor; este status não aprova o merge |

## Achados que pedem atenção humana

### 1. Reprovação do processo: ordem das etapas
- Script: "verificacao.md não vem depois de código do PR (mesmo commit ou ordem invertida)".
- Linha do tempo (`git log`, horário dos commits):
  - d67b45d, 00:22:41: verificação do código até 898d501.
  - c5060d9, e62cb93, 863a7e1, 00:30:14: correções de código e texto depois da verificação.
  - d1b00b5, 00:37:47: registro da reverificação do delta (até 863a7e1).
  - b85ad0c, 00:37:48: nova mudança de código e texto (achados N1 a N4 da reverificação): `analises/negocio.md`, `analises/gerar_analises.py`, `analises/numeros_das_hipoteses.py`, `hipoteses/resultados/H15-picos-de-preco-reais.md`, `tests/test_analises_numeros.py`. Feita depois da última verificação registrada.
  - b56ed03, 00:40:42: QA.
- Leitura factual: o último código do PR (b85ad0c) não foi coberto por verificação. O QA veio depois, mas não substitui a verificação. Decisão sobre como tratar o caso fica com o humano.

### 2. Achados baixos abertos do QA (`agentes/registro/PR-05/qa.md`, "Resumo dos achados")
- Q1. Texto em `analises/negocio.md`: "as 10% horas mais caras" (linhas 86 e 91) falta "das"; termos sem explicação para leigos ("desbalanço", "mediana", "R²", rótulos H04, H18, H24, CET/CEST). O item "custo proxy" citado pelo QA não aparece mais no texto do HEAD; os demais itens não foram reconferidos.
- Q2. `analises/gerar_analises.py` não valida a presença de maio/2022 e maio/2023 nem o conteúdo dos CSVs. Falhas saem como `KeyError` ou `AttributeError` do pandas, sem mensagem de domínio (QA: treino sem maio/2022, treino sem maio/2023, `electricity_prices.csv` só com cabeçalho).
- Q3. `analises/gerar_analises.py:36` cria `<saída>/figuras` antes de ler os dados (linha 37). Se a leitura falhar, a pasta fica vazia.
- Q4. Observação do QA, não é defeito: a seção final é "g" no texto, coerente com a tarefa.

### 3. Achados da reverificação do delta (baixas abertas)
- N1. `analises/negocio.md:22`: "a previsão de produção importa muito mais numa estação do que na outra" soa como fato e contradiz a frase seguinte, que diz que o efeito "não foi medido" (`hipoteses/resultados/H20-posicao-liquida-sazonal.md:34`).
- N2. `analises/numeros_das_hipoteses.py:34` e `:42-46`: `valor()` devolve 2023 para `h15_zero_ou_negativo_abr_mai` (o número correto é 33). Hoje nenhuma figura ou teste usa essa entrada, mas o problema é latente.
- N3. `hipoteses/resultados/H15-picos-de-preco-reais.md:21`: o número foi corrigido de 32 para 33 depois da aprovação (commit c5060d9), sem nota no arquivo nem em `hipoteses/decisoes.md`.
- N4. Linha de uso de IA da correção: agora presente em `agentes/registro/uso_ia_execucoes.csv` (linha 80), adicionada no commit b85ad0c. A verificação não a conferiu.
- Achado 5 (agora baixa, parcial): `analises/negocio.md:7` diz que um teste confere cada número de `analises/numeros_das_hipoteses.py`, mas números como "1,3 e 1,6 vez", "três quartos", "3,6 vezes", "23 dias", "1,15", "−8% a −10%", "casas −56%" e "36 horas" continuam fora dele. Na reverificação, 13 mutações desses números passaram sem falha no teste. As manchetes das seções b, d e f também não são conferidas.
- Achado 11 (baixa, resíduo): o teste de frases aceita dígito colado depois da frase (exemplo: "R² de 0,51" trocado por "0,519" passa).
- Observação da reverificação, não é achado: a lista de horas de preço zero ou negativo em `hipoteses/resultados/H15-picos-de-preco-reais.md:21` está incompleta (faltam 30/05/2023 às 23h CET e as horas de 09h a 10h CET de 21/05 e 28/05). `analises/negocio.md` não depende disso.

### 4. Achados da verificação, situação atual (para rastreio)
- Médias 1 a 4: resolvidas na reverificação. Média 5: parcial, ver item 3.
- Baixas 6 a 10 e 12: resolvidas. Baixa 11: resíduo, ver item 3.
- Nenhum achado crítico na verificação.

## Descrição do programador
## Objetivo
Responder perguntas de negócio além da previsão de consumo (item 2 do enunciado) para líderes de negócio, em `analises/negocio.md`, com um número forte, uma figura e a fonte por pergunta. Tarefa em `agentes/registro/PR-05/tarefa.md`.

## O que mudou
- `analises/negocio.md`: seções a a f (produção solar e risco, tempo, autoconsumo, empresas e residências, capacidade instalada e saídas, preço) e a seção g "Erro em euros por hora do dia", marcada como **pendente** até o PR-04.
- `analises/gerar_analises.py`: lê `data/extraido/` e gera `analises/figuras/*.png` (6 figuras) e `analises/numeros_calculados.json` (só agregados).
- `analises/calculos.py`: funções puras (razão produção/consumo, capacidade em MW, consumo por ponto, posição líquida por hora, fração de dias com venda) e `tests/test_analises_calculos.py`.
- `analises/numeros_das_hipoteses.py` e `tests/test_analises_numeros.py`: cada número vindo de uma hipótese (H04, H06, H08, H15, H16, H18, H20, H24) é conferido contra o texto do arquivo de resultado citado; o teste também confere que os números calculados do JSON aparecem em `negocio.md` e que toda figura é usada.
- `pytest.ini`: `pythonpath = src .` para importar o pacote `analises` nos testes.
- `requirements.txt`: `matplotlib>=3.8`.
- Nenhum arquivo de `data/` entra no Git.

## Decisões e alternativas descartadas
- Números de hipóteses ficam como constantes citadas e testadas, e não recalculados, porque os testes originais levam minutos e rodam em `hipoteses/scripts/`. A alternativa (recalcular tudo no PR) duplicaria código de teste de hipótese.
- Os números 42% e 91%, 70,7 e 148,2 MW e −15% vêm da fase 0 e foram **recalculados** no script: 42,3% e 91,1%; 70,7 e 148,2 MW; −15,0%.
- Divergência registrada no texto: a fase 0 cita 58 MW de capacidade residencial no fim do período, e a conta do script dá 60,5 MW em 29/05/2023 (o total de 148,2 MW bate).
- A frase "dobrou" da H20 não foi usada: a razão das horas de venda entre os dois maios foi 1,29 (H20 inconclusiva). O texto usa o retrato de maio de 2023.
- Causa da queda do consumo empresarial: não afirmada (hipótese 13 da fase 0 não foi testada).

## Como testar localmente
```bash
pip install -r requirements.txt
python -m pytest -q tests/test_analises_calculos.py tests/test_analises_numeros.py
python -I analises/gerar_analises.py data/extraido analises   # com os dados em data/extraido
```

## Riscos conhecidos
- O resultado de preço (f) vale para a primavera de 2023, um período calmo; a crise de 2022 não foi medida (H08).
- Os números de hipóteses dependem do texto dos arquivos de resultado; se um resultado for reescrito, o teste falha e o texto precisa ser revisado.
- Os dados terminam em maio de 2023: nada é dito sobre o verão de 2023.
- O teste da seção g não existe ainda; a seção é um esqueleto.
- Números do texto fora de `analises/numeros_das_hipoteses.py` (por exemplo 1,3 e 1,6 vez da H20, as 36 horas) são citados à mão e não passam pelo teste de rastreabilidade.

## Código de terceiros (com links)
Nenhum. Dependência nova: `matplotlib` (figuras PNG); pandas e pyarrow já estavam no projeto.

## Notas para próximas tarefas
- PR-04: preencher a seção g com `resultados/previsoes_modelo.parquet` (erro em euros por hora do dia) e acrescentar a figura `g_erro_em_euros_por_hora.png` (o teste de figuras exige que toda figura seja citada).
- Testar por que o consumo por ponto das empresas caiu 15% (crise contra entrada de clientes menores) antes de dar uma causa à liderança.
- Medir a concentração do custo nas horas caras em janelas de 2022 (H08).
- Achados baixos do QA deixados como nota (decisão do portão): (1) `gerar_analises.py` não valida a presença de maio/2022 e maio/2023 nem o conteúdo dos CSVs, e a falha sai como `KeyError` ou `AttributeError` do pandas, em vez de uma mensagem de domínio; (2) o script cria `<saida>/figuras` antes de ler os dados, e a pasta fica vazia se a leitura falhar.
- Itens de texto abertos: jargão sem explicação em `negocio.md` ("custo proxy", "desbalanço", "mediana", "R²", rótulos H18/H24/H04, CET/CEST) e a frase "as 10% horas mais caras" (falta "das"); o "MAE" definido em "Como ler" não é usado nas seções.
- Etapas do processo: verificação (aprovada com ressalvas, 12 achados corrigidos), reverificação do delta (aprovada com ressalvas) e QA (aprovado com ressalvas).

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01Afg294BXZCrwpqVUZG77rV

## Uso de IA
Linha correspondente de `agentes/registro/uso_ia.csv`:

```
PR-05,PR-05,REPROVADO PELO PROCESSO,baixa,"baixa: analises descritivas e figuras, sem atributo, modelo, banco ou API; so agregados; escopo de texto e figuras",22,881,1,,,,,,,,,,"Auditoria de 2026-12-21 contra origin/main, HEAD b56ed03. Status pelo script scripts/auditar_pr.py: REPROVADO PELO PROCESSO. Unica falha: ordem (verificacao.md nao vem depois de todo codigo do PR); o ultimo commit de codigo, b85ad0c (00:37:48), vem um segundo depois de d1b00b5 (00:37:47), que registra a reverificacao. As outras checagens passam (vereditos, testes, sem data/ nem .env, hipoteses aprovadas, linhas de uso de IA). escopo = git diff --shortstat origin/main...HEAD: 22 arquivos, 879 insercoes, 2 delecoes (escopo_linhas = 881). revisoes = 1 volta ao programador (correcao dos achados da verificacao); a verificacao chama o delta de revisao 2, divergencia de nome registrada aqui. Execucoes da frente PR-05 em uso_ia_execucoes.csv: programador 2 (implementacao e correcao), verificador 2 (verificacao e reverificacao), qa 1, auditor 1 (esta). Tokens e usd nao medidos em nenhuma execucao: fonte estimado, pct_* e usd_* vazios. complexidade baixa e classificacao do auditor pelo escopo (texto e figuras descritivas, sem atributo, modelo, banco ou API); processo.md nao define criterios de complexidade."
```

Execuções da frente PR-05 em `agentes/registro/uso_ia_execucoes.csv`: programador 2, verificador 2, qa 1, auditor 1. Todas com fonte `estimado`; tokens e usd não medidos, pct_* e usd_* vazios.

Observação de registro, fora do PR-05 (não alterada): em `agentes/registro/uso_ia.csv`, a linha do PR-02 tem 17 campos, e o cabeçalho tem 18.
