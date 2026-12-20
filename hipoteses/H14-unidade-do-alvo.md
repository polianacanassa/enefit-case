# H14 — A unidade do alvo (`target`) é kWh

Status: aprovada
Grupo: dados
Nível: A
Origem: fase 0 (F5): a documentação da competição não informa a unidade do alvo. A fase 0 mediu rendimento solar de cerca de 3,4 a 3,9 por kW de capacidade por dia nos meses de pico e a razão produção/capacidade ao meio-dia entre 0 e 0,95 (H10), compatíveis com kWh, mas não há prova.
Por que importa: A unidade condiciona a conversão do erro em euros (preço em €/MWh), logo H08 e todo relatório de custo. Um fator 1.000 errado muda a conclusão de negócio.
Como testar: Teste de ordem de grandeza com a física dos painéis, sem usar o preço: (1) razão produção horária ÷ `installed_capacity` (foto de D-2) no máximo de cada unidade em dias de céu claro de junho–julho; (2) soma diária de produção ÷ capacidade em dias claros de junho–julho; (3) consumo anual por ponto de medição em residenciais (`eic_count`). Comparar com as faixas físicas esperadas para 58–59° N.
Confirma se: o máximo horário de produção por kW fica entre 0,6 e 1,0 em dias claros de verão (kWh por hora por kW), a soma diária por kW fica entre 3 e 7 em dias claros de junho–julho, e o consumo anual por ponto residencial fica entre 1.500 e 20.000.
Refuta se: qualquer uma das três medidas fica uma ordem de grandeza fora da faixa (por exemplo, o máximo horário por kW acima de 10 ou abaixo de 0,06, o que apontaria Wh ou MWh).
Tempo estimado: 1 h | Impacto: alto
Prioridade sugerida: Bloqueia a conversão do erro em euros: roda cedo, antes de H08.
Observações: A faixa de consumo é larga de propósito: o dado agregado não identifica o cliente (ver H25). Confirmar kWh não prova a unidade, só exclui Wh e MWh; se a documentação da competição passar a informar a unidade, ela prevalece e o teste vira conferência.
