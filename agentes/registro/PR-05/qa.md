# QA — PR-05

Veredito: APROVADO COM RESSALVAS

Escopo mínimo, sem refazer a verificação. Testes funcionais em `tests/funcionais/test_pr05_funcional.py` (18 passam; partes reais pulam sem `data/extraido`). `pytest tests/test_analises_calculos.py tests/test_analises_numeros.py`: 59 passam.

## Critérios de aceite
| Critério | Teste | Resultado |
|---|---|---|
| Seções a–f, cada uma com número forte, figura existente e fonte; seção final "Erro em euros por hora do dia" pendente | `test_secoes_a_a_f_e_pendente_final`, `test_secao_tem_numero_forte_figura_e_fonte` (6 casos), `test_links_de_hipoteses_existem` | Passou. A seção final é a "g" e diz PENDENTE, PR-04. |
| Números rastreáveis | 6 números sorteados conferidos contra o resultado citado: H18 inclinação 4,1% e R² 0,51; H04 9,7%/1,6%/3,97; H16 −56%/−39%/razão 1,15; H06 767 quedas, 28.024 kW, 104.435 kW, 16,2%; H08 1,95/3,36/2,79 e 15,7–17,2%; H20 97%/100%/1,29/1,64 (mais H24 7,02 e 4,65, H15 36 horas e 33 em abr/mai) | Passou. Todos batem. Sem divergência. |
| Nada de `data/` no Git | `git ls-files data` vazio; `git diff --name-only origin/main...HEAD` sem `data/`; teste `test_nada_de_data_no_git` | Passou |
| Linguagem para leigos | Leitura como pessoa de negócio | Passou com ressalvas (ver abaixo) |

Jargão ou erro de texto em `analises/negocio.md`:
- Seção f, número forte e primeiro item: "as 10% horas mais caras" (falta "das": "os 10% das horas mais caras").
- "custo proxy" (seção f, item 2) sem explicação; "desbalanço" nunca é definido (o CLAUDE.md define, o texto não); "mediana" não explicada; "R²" aparece sem definição (seção b); "MAE" está definido em "Como ler" mas não é usado em nenhuma seção.
- Rótulos "H18", "H24", "H04" etc. aparecem como links; o leigo não sabe o que são (um "H = hipótese" na abertura resolveria).
- Seção f: "hora local", "CET/CEST" e "+1 h, H27" na fonte sem explicação.
Todas baixas.

## Casos extremos
Execução ponta a ponta com os dados reais: `python -I analises/gerar_analises.py data/extraido <tmp>` rodou em 3 s e gerou as 6 figuras PNG e o JSON; o JSON é idêntico ao versionado. Nada foi gravado fora da pasta de saída (nenhum arquivo novo no repositório nem em `data/`; `git status` limpo).

| Caso | Comportamento esperado | Obtido | Passou? |
|---|---|---|---|
| Treino sem maio/2022 | Erro claro ou tratamento | `KeyError: Period('2022-05', 'M')` com traceback do pandas, sem JSON; resta a pasta `figuras/` vazia | Falha sem resultado errado, mas mensagem críptica |
| Treino sem maio/2023 (fim em abril) | Idem | `KeyError: Period('2023-05', 'M')`, sem JSON | Idem |
| Pasta de dados inexistente | Erro claro | `FileNotFoundError` com o caminho de `train.csv`; a pasta de saída `figuras/` é criada antes da leitura e fica vazia | Erro claro; efeito colateral menor |
| `electricity_prices.csv` com hora duplicada | Guarda barra | `ValueError: forecast_date duplicado: a premissa de hora única por linha não vale` | Passou |
| Preço com hora fora da grade (xx:30) | Guarda barra | `ValueError: horas ausentes fora do padrão CET/CEST ... ['2021-09-09 08:00:00']` | Passou (a mensagem cita a hora ausente, não a fora de grade) |
| Preço com hora faltando no meio | Guarda barra | `ValueError: horas ausentes fora do padrão CET/CEST ... ['2021-09-13 12:00:00']` | Passou |
| `electricity_prices.csv` só com cabeçalho | Erro claro | `AttributeError: 'NaTType' object has no attribute 'unit'` dentro do pandas, sem mensagem de domínio | Falha críptica |
| Mês sem nenhum dia de venda (sintético) | 0,0 | `fracao_dias_com_venda` devolve 0.0; com venda todo dia, 1.0 | Passou |
| Mês ausente em `fracao_dias_com_venda` | Erro, nunca número falso | Levanta exceção (não devolve valor silencioso) | Passou |
| Dia de troca de horário (hora nula/duplicada), segmento sem histórico, previsão do tempo, condado 12 | Fora do alcance deste PR (só agregados históricos; não usa previsão nem estações) | Não testado | n/a |

Nenhum caso produziu resultado silenciosamente errado. Todas as falhas são encerramentos com traceback, em dados que não são os do case (o case sempre traz mai/22 e mai/23).

## Resumo dos achados
Nenhum bloqueante.
1. Baixa: texto com erro "10% horas mais caras" (seção f, 2 ocorrências) e termos técnicos sem explicação (custo proxy, desbalanço, mediana, R², H-códigos, CET/CEST).
2. Baixa: `gerar_analises.py` não valida a presença de maio/2022 e maio/2023 nem do conteúdo dos CSVs; falhas aparecem como `KeyError` ou `AttributeError` do pandas, sem mensagem de domínio.
3. Baixa: `main` cria `<saida>/figuras` antes de ler os dados, deixando pasta vazia quando a leitura falha.
4. Observação: a seção final é "g" no texto (a tarefa lista a–f e uma seção final); coerente com a tarefa.

## Repetição do QA após o commit b85ad0c (revisão 3)

Veredito: APROVADO COM RESSALVAS (as mesmas ressalvas baixas do QA anterior, nenhuma nova).

| Item | Resultado |
|---|---|
| 1. pytest (`test_pr05_funcional.py`, `test_analises_calculos.py`, `test_analises_numeros.py`) | 77 passaram, 0 falhas |
| 2. `python -I analises/gerar_analises.py data/extraido <pasta temporária>` | Rodou sem erro; `numeros_calculados.json` idêntico ao versionado (`cmp`); as 6 figuras (a a f) foram geradas |
| 3. Figuras citadas e dados fora do Git | `analises/negocio.md` cita as 6 figuras existentes em `analises/figuras/`; `git ls-files data` vazio (0 arquivos); sem alterações não commitadas no repositório antes deste registro |
| 4. Clareza das linhas 7 e 22 de `negocio.md` | Ver abaixo |

Leitura como pessoa de negócio:
- Linha 22 (dezembro de 2022 cobriu 0,4% do consumo; "menos de 1%" e "0,4%" são coerentes): clara. Diz o que se sabe (a produção quase some no inverno) e, com honestidade, o que não foi medido (qual erro pesa mais em cada estação). Único atrito: "posição de compra e venda" e "H20" são jargão, mas não impedem a compreensão da conclusão.
- Linha 7 ("Como reproduzir"): clara para quem reproduz, mas é um parágrafo técnico (nomes de arquivos, "arquivo de resultado", códigos H). Não é lida por líder de negócio e deixa explícito que as razões de 1,3 e 1,6 vez da H20 não passam por teste automático, o que é uma ressalva transparente e correta.

Ficou aberto (nenhum bloqueante):
- Mantêm-se as 4 baixas do QA anterior: jargão residual (custo proxy, desbalanço, mediana, R², códigos H, CET/CEST), falta de validação de domínio em `gerar_analises.py` (erros de pandas em vez de mensagem clara), pasta `figuras` criada antes da leitura dos dados, e a seção final "g" (coerente com a tarefa).
- Itens abertos da verificação 3 (formas das manchetes b e f, 4% e 17%, não conferidas por teste) não foram refeitos aqui por estarem fora do escopo.
- Seção "Erro em euros por hora do dia" segue pendente por depender do PR-04, como previsto.
