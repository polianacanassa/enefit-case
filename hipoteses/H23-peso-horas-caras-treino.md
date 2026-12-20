# H23 — Dar mais peso às horas caras no treino reduz o custo em euros

Status: aprovada
Grupo: modelagem
Nível: C
Origem: fase 0 (F22): liga a métrica de negócio ao treino, como estudo futuro imediato.
Por que importa: Se o treino ponderado reduz o custo de desbalanço sem piorar muito o MAE, o modelo de produção passa a ter uma função de perda alinhada ao negócio.
Como testar: Mesmo modelo, com e sem `sample_weight`. Peso por linha de treino = preço da hora ÷ mediana móvel de 30 dias do preço, truncado entre 0,5 e 5 (definido antes do teste); preços negativos usam o piso de 0,5. O preço só é usado nas linhas de treino já passadas, sem entrar no atributo de nenhuma previsão (sem vazamento). Validação temporal no relógio, jan–mai/2023; métricas: custo proxy de H08 e MAE.
Confirma se: o custo proxy cai pelo menos 3% e o MAE sobe no máximo 2%.
Refuta se: o custo proxy cai menos de 1%, ou o MAE sobe mais de 5%.
Sequência: depende de H08. Só roda se H08 confirmar.
Tempo estimado: 3 h | Impacto: médio
Prioridade sugerida: Baixa: só depois de H08.
Observações: Peso por preço de D no treino só é válido na avaliação do passado; em produção o peso do dia ainda não existiria às 11h, mas não é necessário porque o treino usa dias já realizados. Resultado intermediário é inconclusivo.
