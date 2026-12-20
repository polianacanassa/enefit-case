# Resultado — H12

Hipótese: [H12](../H12-correcao-vies-previsao-radiacao.md)
Script: [H12-correcao-vies-previsao-radiacao.py](../scripts/H12-correcao-vies-previsao-radiacao.py) (usa [comum_nivel_b.py](../scripts/comum_nivel_b.py))
Veredito: REFUTADA
Critério aplicado: Confirma se o viés médio da previsão em horas de dia é diferente de zero em mais de 10% da radiação média observada em pelo menos metade dos pontos mapeados, e a correção reduz o MAE de produção em pelo menos 2%. Refuta se o viés médio é menor que 5% da radiação média na maioria dos pontos, ou a correção não reduz o MAE de produção.
Tipo de teste: Parte 1 de dados (tempo medido). Parte 2 de modelo/atributo no relógio dos dados (correção só com observações de D-2 ou antes, previsão de D-1, produção). Decisões do portão aplicadas: histórico convertido de UTC+3 fixo para a hora local; radiação prevista truncada em zero.

## Parte 1 — viés da previsão

Previsão `surface_solar_radiation_downwards` (horizonte 22–45 h, rodada de D-1) contra `shortwave_radiation` observado (histórico em hora local), em horas de dia (observação >0 ou previsão >0), média do período inteiro por ponto de grade. 1.707.662 pares, 112 pontos.

| Pontos | n | Viés relativo médio | Mínimo a máximo | \|viés\| >10% | \|viés\| <5% |
|---|---|---|---|---|---|
| mapeados a condado | 49 | +4,28% | +1,2% a +8,0% | 0 (0%) | 32 (65%) |
| todos | 112 | +4,39% | −19,2% a +9,0% | 2 (2%) | 62 (55%) |

- Nenhum ponto mapeado tem viés acima de 10% (critério de confirmação: pelo menos metade) e 65% têm viés abaixo de 5%, a maioria (critério de refutação: a maioria abaixo de 5%).
- O viés tem sinal sazonal que a média do ano esconde: previsão acima do observado no verão (+7,7% em junho, +10,0% em julho, +10,7% em setembro) e abaixo no inverno (−9,4% em novembro, −23,7% em dezembro, −12,3% em janeiro). Por ponto e mês, 23% das 1.344 células têm |viés| acima de 10% e 45% abaixo de 5%. Por hora do dia, o viés é de +5% a +7% entre 7h e 17h, e as horas de borda (0h–4h, 20h–23h) têm viés negativo grande porque a observação é pequena e a previsão zero.
- Verificação do alinhamento da decisão 1 (independente do alvo): com o rótulo original do histórico, no inverno a correlação entre previsão e observado (média nacional) é máxima com +1 h (0,983, contra 0,898 em zero); depois da conversão para hora local, é máxima em zero (0,983). No verão nada muda (0,991 em zero nos dois casos). Isso confirma, com outra fonte, a conversão de fuso: com ela, previsão e observado ficam alinhados o ano todo.
- Conversão do histórico: 1.710.802 linhas, 790.274 deslocadas (46,2%); 452 linhas descartadas (hora duplicada do outono) e 4 horas locais ausentes (as lacunas da troca).

## Parte 2 — correção e efeito no MAE de produção

Correção: fator multiplicativo por estação e hora do dia = soma observada ÷ soma prevista nos 30 dias que vão de D-31 a D-2 (mínimo de 15 pares), limitado a [0,5; 2], aplicado às duas colunas de radiação. A mediana do fator é 0,970 (p5 0,82; p95 1,10), e 47% das linhas ficam sem correção por falta de histórico.

| Janela | MAE bruta | MAE corrigida | Variação |
|---|---|---|---|
| 2023-02 | 14,28 | 15,01 | −5,11% |
| 2023-03 | 38,27 | 38,26 | +0,05% |
| 2023-04 | 69,97 | 70,42 | −0,63% |
| 2023-05 | 81,67 | 82,29 | −0,77% |
| **Agregado** | **51,74** | **52,18** | **−0,85%** |

- A correção piora o MAE de produção em 0,85% no agregado, contra o mínimo de +2% do critério de confirmação, e não melhora nenhuma janela.
- O erro da radiação em si não melhora: MAE de 35,33 W/m² (bruta) contra 35,62 (corrigida) nas horas de dia de fevereiro a maio de 2023; o viés cai de +4,57 para +4,18 W/m², sem ganho de acurácia.

Desvios do desenho:
- "Viés médio" foi calculado como a média do período inteiro (de dia), por ponto, para aplicar o critério; o viés por mês e hora é descrito à parte. O desenho cita viés "por ponto de grade, mês e hora" sem dizer como agregar para o critério.
- A correção usa só dias até D-2 (nada de D-1 até 10h), para não arriscar vazamento; o desenho permite observações até D-1 10h. Janela de 30 dias, fator multiplicativo e limites fixados antes de rodar.
- A correção também escala a radiação direta da previsão, que tem outra definição (valores acima da global), com o fator calculado na global.
- Janelas fev–mai/2023, treino congelado no início de cada janela, 3 sementes (mesmos hiperparâmetros do módulo comum). Para o modelo de produção usa a versão A de clima (média dos pontos mapeados).

Limitações:
- O resultado da Parte 2 está na faixa do ruído entre sementes (1% a 2% do MAE), então uma correção de 2% seria difícil de distinguir; mas o sinal é negativo em três das quatro janelas.
- O viés sazonal é real e de sinais opostos (verão positivo, inverno negativo), e um fator por estação, hora e 30 dias o acompanha com atraso; não foi testada uma correção por mês ou por regime de nuvens.
- O teste não separa quanto do erro de produção vem do tempo e quanto do modelo.

Implicação proposta: não corrigir a previsão de radiação com o histórico recente. O viés médio é pequeno (+4,3%) e a correção multiplicativa por 30 dias não reduz o erro de produção. A verificação de alinhamento (hora local) é um subproduto útil: previsão e histórico convertido coincidem em hora o ano todo. Não bloqueia as hipóteses seguintes.
