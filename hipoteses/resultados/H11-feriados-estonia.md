# Resultado — H11

Hipótese: [H11](../H11-feriados-estonia.md)
Script: [H11-feriados-estonia.py](../scripts/H11-feriados-estonia.py) (usa [comum_nivel_b.py](../scripts/comum_nivel_b.py))
Veredito: CONFIRMADA (o ganho vem dos feriados em dia útil; nos de fim de semana é desprezível)
Critério aplicado: Confirma se o indicador reduz o MAE de consumo nos dias de feriado em pelo menos 15%, sem piorar o MAE total em mais de 0,5%. Refuta se a redução do MAE nos feriados é menor que 5%.
Tipo de teste: modelo/atributo, no relógio dos dados. Calendário da biblioteca `holidays` (país EE), versão **0.111**, como decidido no portão.

Desenho executado (fixado antes de ver resultados): modelo de consumo em nível (LightGBM, 300 árvores, 2 sementes), com hora, dia da semana, mês, dia do ano, unidade, capacidade (D-2), lags de 48 h e 168 h e clima previsto com radiação. **A** = esse modelo; **B** = A + `feriado` (o dia é feriado) + `vespera` (o dia seguinte é feriado). Cada feriado de 01/12/2021 a 31/05/2023 foi previsto com treino só até D-2, com A e B retreinados por feriado. O MAE total usa janelas mensais de dez/2021 a mai/2023 (18 meses), treino congelado no início de cada janela.

## Calendário gerado

Feriados de 2021-12-24 a 2023-05-28 (21 dentro do período, todos retornados pela biblioteca): 24, 25 e 26/12/2021; 01/01/2022; 24/02/2022; Sexta-Feira Santa 15/04/2022; Páscoa 17/04/2022; 1º de maio de 2022; Pentecostes 05/06/2022; Dia da Vitória 23/06/2022; Jaanipäev (Midsummer) 24/06/2022; 20/08/2022; 24, 25 e 26/12/2022; 01/01/2023; 24/02/2023; Sexta-Feira Santa 07/04/2023; Páscoa 09/04/2023; 1º de maio de 2023; Pentecostes 28/05/2023. Vésperas (dia anterior): 23/12/2021, 31/12/2021, 23/02/2022, 14/04/2022, 16/04/2022, 30/04/2022, 04/06/2022, 22/06/2022, 19/08/2022, 23/12/2022, 31/12/2022, 23/02/2023, 06/04/2023, 08/04/2023, 30/04/2023 e 27/05/2023, mais as vésperas que coincidem com outro feriado.

## Evidência

| Medida | A | B | Variação de B |
|---|---|---|---|
| MAE de consumo nos 21 feriados (linhas agrupadas; kWh por unidade-hora) | 87,38 | 69,18 | **−20,84%** (redução) |
| MAE total, todos os dias (18 janelas mensais) | 62,77 | 61,41 | **+2,17%** (B melhor) |
| MAE nos feriados dentro das janelas mensais (treino congelado, n=33.144) | 98,23 | 78,85 | −19,73% |

- **Feriados:** B reduz o MAE em 16 dos 21 feriados, com ganho mediano de 8,75%. O MAE agrupado cai 20,84%, acima do mínimo de 15% e bem acima do limite de refutação (5%).
- **MAE total:** B não piora (melhora 2,17%), e o limite de piora é 0,5%. Por mês, B piora em 5 dos 18 meses (de 0,05% a 0,78%) e melhora em 11.
- **Onde está o ganho:** nos 9 feriados em dia de semana (quinta, sexta ou segunda), B reduz o MAE em quase todos (de 17% a 46%, exceto o 24/12/2021, sem mudança), numa redução de cerca de 29% na média simples dos MAE por feriado (A 140,8; B 100,2). Nos 12 feriados de sábado ou domingo, a redução é de cerca de 3% (A 47,4; B 46,1), e B piora em 5 deles (Natal 2021, Páscoa 2022 e 2023, 20/08/2022). Os dias de fim de semana já são conhecidos pelo dia da semana.
- **Primeiro ano:** nos 2 feriados sem nenhum feriado no treino (24 e 25/12/2021, B sem sinal para aprender) a variação é de −1,13%; nos 19 com pelo menos um feriado no treino, a redução agrupada é 23,17%. O efeito cresce com o número de feriados vistos.
- **Jaanipäev:** 23/06/2022 (Dia da Vitória) cai 27,7% no MAE (149,1 para 107,7) e 24/06/2022 cai 17,6% (108,4 para 89,3).

Desvios do desenho:
- O desenho pede validação deslizando pelos dois anos, com cada feriado previsto com treino só até D-2; o MAE nos feriados faz isso (retreino por feriado). O MAE total de todos os dias usa janelas mensais com treino congelado (e não retreino diário) por custo.
- 2 sementes no lugar das 3 dos outros testes de nível B, também por custo (21 feriados × 2 versões e 18 meses × 2 versões).
- Feriados desde 2021-12-24 (os primeiros 90 dias de dados não têm feriado); dados até 31/05/2023. Feriados de 2021 anteriores a setembro e posteriores a maio de 2023 não entram.
- O modelo de consumo inclui empresas e residenciais, como o alvo do case; o desenho menciona empresas como dominantes.

Limitações:
- Poucos feriados (21 em 18 meses), e cada tipo aparece no máximo duas vezes; o efeito por feriado é ruidoso (de −13,6% a +45,8%).
- B ajuda quase só nos feriados em dia útil; a média do desempenho depende de quantos deles cair em dia útil num ano (em 2023, de março a maio, três dos quatro caem em dia útil).
- O ganho no MAE total (2,17%) vem em boa parte de meses com feriados em dia útil (junho e julho de 2022, abril e maio de 2023) e pode ser em parte ruído entre sementes e treino congelado.
- Não separa o efeito do feriado do efeito da radiação alta do Jaanipäev (consumo líquido).

Implicação proposta: incluir `feriado` e `vespera` da biblioteca `holidays` (EE) como atributos do modelo de consumo, registrando a versão da biblioteca (0.111) e a lista de feriados gerada. O calendário é conhecido com antecedência, então é válido no relógio. Para o Jaanipäev, a redução do MAE é de 17,6% a 27,7%. Tarefa de PR, se aprovado.
