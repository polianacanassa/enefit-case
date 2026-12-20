# Resultado — H05

Hipótese: [H05](../H05-producao-noturna.md)
Script: [H05-producao-noturna.py](../scripts/H05-producao-noturna.py)
Veredito: CONFIRMADA (limitada a 2 de 67 unidades; o efeito em carteira é pequeno)
Critério aplicado: Confirma se existe pelo menos uma unidade com produção média noturna em dezembro–janeiro acima de 1% da sua produção média do meio-dia de junho, e essa produção não desaparece com deslocamento de ±2 h. Refuta se, em dezembro–janeiro, a produção noturna é zero (ou abaixo de 0,1% do meio-dia de junho) em todas as unidades.
Tipo de teste: física/comportamento, tempo medido. Janela noturna = 22h–3h; meio-dia de junho = hora 12 de junho de 2022 (único junho completo).

Evidência (razão = produção média 22h–3h em dez–jan ÷ produção média do meio-dia de junho, por unidade; 67 unidades com meio-dia de junho positivo):

| Janela | Unidades >1% | Unidades >0,1% | Unidades com média zero | Máximo |
|---|---|---|---|---|
| 22h–3h (principal) | 2 | 11 | 16 | 1,49% |
| deslocada −2 h (20h–1h) | 2 | 11 | 13 | 1,45% |
| deslocada +2 h (0h–5h) | 2 | 11 | 16 | 1,48% |

- As duas unidades acima de 1% são as mesmas nas três janelas: a unidade 42 (condado 10, empresa, tipo 3; 10,1 kWh à noite contra 682,7 kWh de meio-dia, razão 1,49%) e a unidade 56 (condado 14, empresa, tipo 3; razão 1,09%). Nas janelas deslocadas ficam em 1,45% e 1,48% (unidade 42) e 1,10% e 1,10% (unidade 56), ou seja, a produção não desaparece. A referência `razão jun` dessas unidades é 5,9% (unidade 42) e 0,12% (unidade 56): a noite de dezembro da unidade 56 é maior que a de junho, o que não é crepúsculo.
- Entre as 11 unidades acima de 0,1% há empresas e residenciais, todas de `product_type` 1 ou 3 (e uma de tipo 2, com razão 0,09%).
- Por tipo, só `is_business=1` com `product_type=3` tem unidades acima de 1% (2 de 16). A mediana das razões é próxima de zero em todos os grupos (0,0000 a 0,0002).
- A carteira em geral: no inverno 23% das observações das 22h–3h são positivas, com mediana de 0,155 kWh quando positivas. O perfil médio por unidade é 0,6 kWh à noite, praticamente constante entre 20h e 6h (0,6–0,7), contra 15,3 kWh ao meio-dia. A fração de observações positivas é de 22% a 25% em todas as horas da noite, também sem relação com a luz.
- Em junho a razão mediana é 0,0001 e só 3 unidades passam de 1%.

Desvios do desenho:
- O desenho pede "a mesma estatística depois de deslocar o alvo em ±2 h"; apliquei isso deslocando a janela noturna (20h–1h e 0h–5h), que em dezembro e janeiro continua sem luz possível.
- Meio-dia de junho = hora 12, só junho de 2022. Dezembro–janeiro agrupa dez/2021, jan/2022, dez/2022 e jan/2023.
- Não comparei com `product_type` além da tabela de contagem acima.

Limitações:
- O deslocamento de ±2 h dentro da noite de inverno quase não muda a estatística por construção: ele mostra que o resultado não vem de uma hora específica, mas não separa fuso de geração não solar (isso depende de H01, que no inverno mostrou +1 h só no clima medido, não no alvo).
- Só 2 de 67 unidades passam do limiar, e as razões são de 1% a 1,5%: em carteira a produção noturna é irrelevante em volume. A hipótese de que tratá-la separadamente melhora a previsão não foi testada.
- A produção noturna pode vir de netting horário ou consumo negativo de inversores (observação da hipótese). O teste não distingue geração de artefato de medição.
- Unidade 42 tem 5,9% em junho também, o que sugere uma base de geração contínua mais ampla que a de inverno.

Implicação proposta: o dado sustenta uma componente de base só para um pequeno grupo de unidades (empresas de `product_type=3`, a começar pelas unidades 42, 56 e 49); para as demais, tratar o alvo noturno como zero com ruído de 0,6 kWh. Se aprovado, tarefa de PR: componente de base ou atributo de "produção noturna histórica" por unidade, sem forçar zero nessas unidades; checar com o dono dos dados se a geração é não solar. Não bloqueia as próximas hipóteses.
