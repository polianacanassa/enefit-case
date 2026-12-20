# H19 — A correlação positiva entre preço e consumo é causada pelo frio, e desaparece ou muda de sinal ao controlar pela temperatura

Status: aprovada
Grupo: mercado/negócio
Nível: C
Origem: fase 0 (F14): a correlação entre preço e consumo ficou levemente positiva, mesmo nos contratos de preço horário e mesmo comparando dentro da mesma semana e hora. Provavelmente o frio aumenta consumo e preço ao mesmo tempo.
Por que importa: Análise de preço sem controle pelo tempo engana: a correlação ingênua parece dizer que quem consome mais paga mais caro, e esconde a resposta ao preço (H07).
Como testar: Para residenciais, tipos 3 (spot) e 1 (fixed), calcular três correlações entre preço horário de D (passo explicativo) e consumo por ponto: (a) ingênua; (b) dentro da mesma semana e hora; (c) após remover o efeito da temperatura média do condado, com faixas ou spline (ver H24), da hora do dia e do tipo de dia, por regressão. Comparar (a), (b) e (c).
Confirma se: a correlação ingênua é positiva (acima de 0,05) e, após controlar a temperatura (c), cai em valor absoluto pelo menos 50% ou muda de sinal.
Refuta se: a correlação (c) cai menos de 20% em relação à (a) e mantém o mesmo sinal.
Sequência: roda primeiro. H07 (F15) só roda se esta hipótese confirmar, e usa o controle de temperatura definido aqui.
Tempo estimado: 2 h | Impacto: médio
Prioridade sugerida: Pré-requisito de H07; sem ele a leitura de sensibilidade ao preço fica ambígua.
Observações: A fase 0 já mostra que o controle por semana e hora não bastou; o teste novo é o controle explícito por temperatura. Preço e consumo também compartilham o padrão diário de demanda, tratado pelo controle da hora do dia. Resultado intermediário (queda entre 20% e 50%) é inconclusivo.
