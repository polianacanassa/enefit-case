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
