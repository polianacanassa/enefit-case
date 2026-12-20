# H09 — A crise de preços de 2022 reduziu o consumo por cliente de forma persistente, e treinar com todo o histórico enviesa a previsão de 2023

Status: proposta
Grupo: mercado/negócio
Origem: `electricity_prices.csv`: média trimestral de 122 €/MWh (3º tri/2021), 275 €/MWh (3º tri/2022), 99 €/MWh (1º tri/2023) e 66 €/MWh (2º tri/2023). A base de clientes cresceu de 3.159 para cerca de 6.670 pontos de medição (`eic_count`) no período, com mudança de composição.
Por que importa: se houve mudança de comportamento (economia de energia, troca de aparelhos, mais autoconsumo) que persiste ou reverte em 2023, a escolha da janela de treino e o peso de dados antigos mudam. Para o negócio, indica se a demanda por cliente voltou ao patamar pré-crise.
Como testar: consumo por ponto de medição (alvo de consumo dividido por `eic_count` da foto correspondente), para residenciais, por mês, ajustado por temperatura (regressão do consumo diário por cliente em graus-dia de aquecimento, estimada em set–dez/2021). Comparar resíduos médios em set–dez/2021, set–dez/2022 e jan–mai/2023, por tipo de produto. Em seguida, comparar na validação temporal (jan–mai/2023) um modelo treinado com todo o histórico contra um com peso maior nos últimos 6 meses.
Confirma se: o consumo por cliente ajustado por temperatura em set–dez/2022 é pelo menos 7% menor que em set–dez/2021, e o modelo com peso recente reduz o MAE de consumo em jan–mai/2023 em pelo menos 2%.
Refuta se: a diferença ajustada é menor que 3% ou o modelo com peso recente não melhora o MAE.
Tempo estimado: 3 h | Impacto: médio
Prioridade sugerida: 7. Relevante para a janela de treino, mas confundida por várias mudanças simultâneas.
Observações: a composição da carteira mudou muito (clientes novos com painéis maiores consomem menos da rede por autoconsumo), o que pode imitar uma queda de comportamento; o teste por tipo de produto e por unidade de previsão ajuda, mas não elimina. O `eic_count` da foto D-2 é o que o modelo veria; para análise descritiva pode-se usar a foto do mesmo dia.
