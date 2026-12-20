# H05 — Parte das unidades tem produção noturna que não é fotovoltaica (outra geração ou erro de medição), e tratá-la separadamente melhora a previsão de produção

Status: aprovada
Grupo: físico/clientes
Nível: A
Origem: em `train.csv`, 33,8% das observações de produção nas horas 23h, 0h, 1h e 2h são maiores que zero; o percentil 99 é 21 kWh e o 99,9 é 67 kWh. Na latitude da Estônia (58–59° N) há crepúsculo nas noites de junho, mas não em dezembro e janeiro. Combinada com a fase 0 (F1): a produção de madrugada seria geração não solar ou artefato de medição; a fase 0 observa que, no inverno, cerca de 0,7% da produção do dia cai em cada hora, inclusive à noite.
Por que importa: se existe geração não solar (pequenas eólicas, cogeração, baterias, geradores de empresas), o modelo precisa de uma componente de base que não depende da radiação, e a decisão de negócio de tratar todo prosumidor como "solar" fica errada para esses clientes. Se for artefato de fuso (H01), a correção é outra.
Como testar: por unidade de previsão, calcular a produção média nas horas de 22h a 3h em dezembro e janeiro (sem luz possível em qualquer convenção de fuso) e em junho. Comparar com `is_business` e `product_type`. Como controle, a mesma estatística depois de deslocar o alvo em ±2 h.
Confirma se: existe pelo menos uma unidade com produção média noturna em dezembro–janeiro acima de 1% da sua produção média do meio-dia de junho, e essa produção não desaparece com deslocamento de ±2 h.
Refuta se: em dezembro–janeiro a produção noturna é zero (ou abaixo de 0,1% do meio-dia de junho) em todas as unidades, ou seja, a produção noturna positiva é só de verão e explicável por crepúsculo ou fuso.
Tempo estimado: 1,5 h | Impacto: médio
Prioridade sugerida: 5. Teste rápido; o resultado decide se o modelo de produção precisa de uma componente de base.
Observações: a produção noturna pode refletir regras de medição líquida (netting horário) ou consumo negativo de inversores; isso não seria geração. Depende de H01 para interpretar os casos de verão.
