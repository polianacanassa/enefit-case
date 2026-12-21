# Relatório — PR-05: Análises de negócio

Status: APROVADO PELO PROCESSO
Complexidade: baixa
Detalhe da criticidade: sem criticidade alta. São análises descritivas e figuras, sem atributo, modelo, banco ou API, só com agregados. Classificação do auditor pelo escopo; o processo.md não define critérios de complexidade.
Escopo: 24 arquivos / +1051 −2 linhas (1053 no total; `git diff --shortstat origin/main...HEAD`, 16 commits da branch sobre origin/main)
Revisões: 1 (correção dos achados da verificação; a própria verificação chama o delta de "revisão 2"). A correção N1 a N4 (b85ad0c) foi feita depois de veredito APROVADO COM RESSALVAS, sem reprovação; por isso não foi contada como volta. Registrado para decisão humana.

Histórico da auditoria: a primeira auditoria (commit 0970e88, relatório anterior) reprovou pela ordem das etapas: `verificacao.md` não vinha depois do último código do PR (b85ad0c). A ordem foi refeita: a reverificação do b85ad0c (19d6066) e a repetição do QA (e08fcb5) foram commitadas depois do último código. Esta auditoria, com o script, aprova a ordem.

## Etapas
| Etapa | Veredito | Resumo (1 linha) |
|---|---|---|
| Tarefa (programador) | sem veredito (etapa de entrada) | `agentes/registro/PR-05/tarefa.md` salvo em b70ea13, antes da implementação |
| Implementação e correções (programador) | sem veredito (etapa de produção) | 4ddc9e4 a 898d501 (implementação); c5060d9 a 863a7e1 (correção dos achados 1 a 12); b85ad0c (correção dos achados N1 a N4) |
| Verificação (verificador) | APROVADO COM RESSALVAS | `verificacao.md` (três seções, todas com veredito APROVADO COM RESSALVAS): verificação inicial (d67b45d, 12 achados: 5 médias e 7 baixas); reverificação do delta (d1b00b5, N1 a N4 novos); reverificação do b85ad0c (19d6066, N5 e N6 novos). Suíte: 513 passaram, 22 pulados, 3 xfail |
| QA (qa) | APROVADO COM RESSALVAS | `qa.md`: QA em b56ed03 (6 números conferidos, execução ponta a ponta com dados reais, 8 casos extremos, 18 testes funcionais novos) e repetição após b85ad0c (registrada em e08fcb5, 77 testes passam); 4 baixas, sem bloqueante |
| Auditoria (auditor, script) | APROVADO PELO PROCESSO | `scripts/auditar_pr.py PR-05 --base origin/main`: 7 checagens OK. O mesmo resultado com a base padrão (main) |
| Portão do merge (revisão humana) | pendente | Não aprovado pelo auditor; este status não aprova o merge |

## Achados que pedem atenção humana
Nenhum achado crítico nem médio está aberto. Os itens abaixo são os de baixa severidade ainda abertos, copiados das etapas sem reinterpretação. Os achados já resolvidos estão em "Situação dos achados" no fim desta seção.

### 1. Abertos da reverificação do commit b85ad0c (revisão 3, `verificacao.md`)
- **N5 (baixa)**, `analises/numeros_das_hipoteses.py:34`; `tests/test_analises_numeros.py:29`. O texto registrado de `h15_zero_ou_negativo_abr_mai` passou de "abril e maio de 2023 (33)" para "abril e maio de 2023 (33", e perdeu o delimitador da direita. `test_numero_existe_no_resultado_citado` faz busca simples de substring, então um resultado que diga "(331" ou "(33,5" continua passando. Mutações em cópia: "(33;" para "(331;" dá 59 passaram; "(33;" para "(33,5;" também; "(33;" para "(32;" falha, como deve.
- **N6 (baixa)**, `agentes/registro/uso_ia_execucoes.csv:80`. A linha do programador tem a data 2026-12-20, mas as correções que ela descreve estão em commits de 2026-12-21 (c5060d9, e62cb93 e 863a7e1 às 00:30:14 UTC; b85ad0c às 00:37:48 UTC). A linha também junta numa só as duas rodadas de correção (achados 1 a 12 e N1 a N4). O `CLAUDE.md` pede uma linha por execução de agente; se foram duas execuções, falta uma linha. Observação do auditor: a linha existe, então não há agente sem linha e este caso não reprova sozinho; fica para decisão humana.

### 2. Abertos do achado 5 (parcial, baixa; verificação inicial, revisões 2 e 3)
- Achado 5, `analises/negocio.md:7`, `:31`, `:86`; `analises/gerar_analises.py:6`. A linha 7 diz que os números de hipótese "que sustentam as manchetes" são conferidos contra a forma em que aparecem no texto. Só que as manchetes "cerca de 4% maior" (linha 31, H18 −4,14%) e "por só 17%" e "o resultado de 17%" (linhas 86 e 92, H08 17,2%) não são conferidas; o teste confere outra ocorrência (linhas 35 e 91). Mutações "4%" para "6%" e "17%" para "27%" passam. Também continuam fora de `NUMEROS` e das frases do teste: 1,3 e 1,6 vez, três quartos, 3,6 vezes, 23 dias, 1,15, −8% a −10%, "casas −56%" e 36 horas (citados à mão, como a linha 7 declara). As manchetes das seções b, d e f não são conferidas por teste.

### 3. Abertos do achado 11 (resíduo, baixa; revisão 2)
- `tests/test_analises_numeros.py`. O teste de frases aceita dígito colado depois da frase: "R² de 0,51" trocado por "0,519" passa. A situação foi registrada como "resolvido" na revisão 2, com a lacuna anotada no próprio texto da linha.

### 4. Abertos do QA (`qa.md`, "Resumo dos achados"; repetidos sem novidade na repetição após b85ad0c)
- **Q1 (baixa)**, `analises/negocio.md:86` e `:91`: "as 10% horas mais caras" (falta "das"). Termos sem explicação para leigos: "desbalanço" (linha 91), "mediana", "R²" (seção b), rótulos H04, H18, H24 e CET/CEST. Conferência do auditor: "custo proxy", citado pelo QA, não aparece mais no texto atual; "MAE", definido em "Como ler", não é usado nas seções.
- **Q2 (baixa)**, `analises/gerar_analises.py`: não valida a presença de maio/2022 e de maio/2023 nem o conteúdo dos CSVs. Falhas saem como `KeyError` ou `AttributeError` do pandas, sem mensagem de domínio.
- **Q3 (baixa)**, `analises/gerar_analises.py:36`: cria `<saída>/figuras` antes de ler os dados (linha 37). Se a leitura falhar, a pasta fica vazia.
- **Q4 (observação do QA, não é defeito)**: a seção final é "g" no texto; coerente com a tarefa.

### 5. Observações da verificação (não são achados)
- `hipoteses/resultados/H15-picos-de-preco-reais.md:21`: a lista de horas de preço zero ou negativo está incompleta (faltam 30/05/2023 às 23h CET e as horas de 09h a 10h CET de 21/05 e 28/05). `analises/negocio.md` não depende disso.
- "por um erro de soma" (nota da H15): o fato da correção de 32 para 33 está confirmado; a causa não tem como ser verificada.

### Situação dos achados já resolvidos
- Verificação inicial: achados 1 a 4 e 6 a 10 e 12 resolvidos (revisão 2 e 3). Achado 5: parcial, ver item 2. Achado 11: resíduo, ver item 3.
- Revisão 2: N1 (frase de `negocio.md:22`), N2 (`valor()` devolvia 2023), N3 (errata da H15 sem nota) resolvidos na revisão 3. N4 (linha de uso de IA da correção) resolvido com ressalva (N6).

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
PR-05,PR-05,APROVADO PELO PROCESSO,baixa,"baixa: analises descritivas e figuras, sem atributo, modelo, banco ou API; so agregados; escopo de texto e figuras",24,1053,1,,,,,,,,,,"Auditoria de 2026-12-21 contra origin/main (d4b9e55), HEAD e08fcb5; 16 commits do PR. Status pelo script scripts/auditar_pr.py PR-05 --base origin/main: APROVADO PELO PROCESSO (7 checagens OK); a rodada com a base padrao (main local, 4daba38, atras de origin/main) tambem aprovou. A primeira auditoria (0970e88) reprovou pela ordem (verificacao.md sem commit posterior ao ultimo codigo, b85ad0c); a ordem foi refeita: reverificacao do b85ad0c (19d6066) e repeticao do QA (e08fcb5), ambas depois do codigo. escopo = git diff --shortstat origin/main...HEAD: 24 arquivos, 1051 insercoes, 2 delecoes (escopo_linhas = 1053). revisoes = 1 (correcao dos achados da verificacao); a correcao N1 a N4 (b85ad0c) veio depois de veredito aprovado com ressalvas, sem reprovacao, e nao foi contada como volta. Execucoes da frente PR-05 em uso_ia_execucoes.csv: programador 2, verificador 3, qa 2, auditor 2 (anterior e esta). Tokens e usd nao medidos: fonte estimado, pct_* e usd_* vazios. Achados baixos abertos (QA e reverificacao rev. 3) no relatorio; o N6 (linha de uso de IA do programador) pode indicar uma execucao sem linha propria."
```

Execuções da frente PR-05 em `agentes/registro/uso_ia_execucoes.csv`: programador 2, verificador 3, qa 2, auditor 2 (a anterior, reprovada pela ordem, e esta). Todas com fonte `estimado`; tokens e usd não medidos, pct_* e usd_* vazios.

Observação de registro, fora do PR-05 (não alterada): em `agentes/registro/uso_ia.csv`, a linha do PR-02 tem 17 campos, e o cabeçalho tem 18.
