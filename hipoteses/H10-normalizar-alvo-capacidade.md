# H10 — Prever o alvo normalizado (produção por kW instalado e consumo por ponto de medição) e reescalar com a foto de D-2 reduz o erro em relação a prever o alvo em nível

Status: aprovada
Grupo: modelagem
Nível: A
Origem: `client.csv`: a capacidade total cresceu cerca de 74% em 20 meses (70,7 MW para 122,7 MW) e `eic_count` mais que dobrou. A razão produção/capacidade ao meio-dia em `train.csv` fica entre 0 e 0,95, sem nenhum valor acima de 1, sugerindo que a capacidade é um bom denominador físico. Unidades novas surgem ao longo do tempo (69 unidades, a última em nov/2022). Combinada com a fase 0 (F19): prever por kW instalado e por capacidade remove o efeito do crescimento da carteira (a capacidade dobrou no período).
Por que importa: um modelo em nível vê o mesmo céu produzir quantidades crescentes ao longo do tempo e precisa aprender a tendência; com alvo normalizado, a tendência sai do problema e unidades novas aproveitam o aprendizado das antigas. Afeta diretamente a arquitetura do modelo.
Como testar: validação temporal no relógio (treino até D-2, foto de `client.csv` de D-2, clima de D pela previsão). Mesmo algoritmo e mesmos atributos em duas versões: (A) alvo em nível; (B) alvo dividido por `installed_capacity` (produção) e por `eic_count` (consumo) da foto D-2, previsão multiplicada de volta. Avaliar MAE em pelo menos 4 janelas mensais de 2023, separando unidades com mais de 12 meses de histórico e unidades novas.
Confirma se: B reduz o MAE total em pelo menos 3% em pelo menos 3 das 4 janelas.
Refuta se: B não reduz o MAE total em pelo menos 3 das 4 janelas, ou reduz menos de 1% na média.
Tempo estimado: 3 h | Impacto: alto
Prioridade sugerida: 2. Decisão de arquitetura que afeta todo o restante; teste direto.
Observações: para consumo, `eic_count` pode ser um denominador pior (empresas grandes e pequenas contam igual). Combinar com H06: a foto de D-2 fica defasada no início do mês, o que penaliza B nesses dias. Usar a foto do próprio dia D seria vazamento.
