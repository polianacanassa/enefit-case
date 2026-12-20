# H16 — O consumo medido já vem descontado do que o cliente gera e usa na hora, e a radiação explica parte do consumo

Status: aprovada
Grupo: físico/clientes
Nível: A
Origem: fase 0 (F8): funcionamento do medidor do prosumidor; o estudo do Foresight Center (ERR) é compatível com essa leitura.
Por que importa: Se o consumo é líquido do autoconsumo, a radiação explica consumo e produção ao mesmo tempo: num dia nublado os dois erros vão na mesma direção e o erro de previsão da carteira soma em vez de se compensar. Muda atributos e a leitura de H07, H09 e H11.
Como testar: Passo explicativo, com radiação medida de D (só para entender o mecanismo): para o alvo de consumo, em abril a setembro, horas de 10h às 15h, comparar o consumo por ponto de medição em dias de radiação no quartil superior contra dias no quartil inferior, com mesma faixa de temperatura (±2 °C), mesmo tipo de dia (útil, fim de semana, feriado) e mesma unidade. Separar as unidades em dois grupos pela capacidade instalada por ponto de medição (acima e abaixo da mediana). Passo preditivo, válido no relógio: o atributo, se existir, só pode vir da radiação prevista.
Confirma se: em dias claros o consumo por ponto nas horas de 10h às 15h é pelo menos 5% menor que em dias nublados de mesma temperatura e tipo de dia, e o efeito no grupo de maior capacidade por ponto é pelo menos 2 vezes o do grupo de menor capacidade.
Refuta se: a diferença entre dias claros e nublados é menor que 2% ou tem sinal oposto, ou não há gradiente com a capacidade (efeito do grupo de maior capacidade menor que 1,3 vez o do outro).
Tempo estimado: 3 h | Impacto: alto
Prioridade sugerida: Alta: define se consumo e produção são modelados juntos (ver H22) e quanto o erro da carteira se compensa.
Observações: Dias claros também são mais quentes ou mais frios, e fim de semana de verão tem mais gente em casa: os controles de temperatura e tipo de dia são parte do critério. O efeito pode aparecer em empresas por outro motivo (ar-condicionado); o teste separa `is_business`.
