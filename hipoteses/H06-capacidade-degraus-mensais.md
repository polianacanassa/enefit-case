# H06 — A capacidade instalada em `client.csv` é atualizada em degraus no dia 1 do mês, o que torna a capacidade conhecida em D-2 defasada no início de cada mês e eleva o erro de produção nos primeiros dias do mês

Status: proposta
Grupo: dados
Origem: em `client.csv`, 78,6% das linhas com dia 1 do mês têm variação de `installed_capacity` em relação ao dia anterior, contra cerca de 2% nos demais dias. A capacidade total foi de 70,7 MW (set/2021) a 122,7 MW (abr/2023). Há pares de variações opostas no mesmo condado e data entre tipos de produto (por exemplo condado 5, empresas, 2022-11-01: +1.024 kW num produto e −1.010 kW em outro), sugerindo migração de clientes entre contratos.
Por que importa: pelo relógio, para prever D usa-se a foto de `client.csv` de D-2. Para D = dia 1 ou 2 do mês, a foto ainda é do mês anterior e não contém o degrau mensal. Se a produção real já reflete a capacidade nova (ou se a capacidade real cresce continuamente e o registro só anda no dia 1), há um viés previsível. Para o negócio, mostra se o cadastro de clientes está atrasado em relação à rede.
Como testar: calcular a razão produção/capacidade (foto D-2, como o modelo veria) e dividir pela radiação prevista para obter um rendimento normalizado em dias de céu claro. Comparar o rendimento normalizado nos dias 1–2 do mês com os dias 25–31 do mês anterior e 3–7 do mesmo mês, usando só meses de março a setembro. Num segundo passo, medir o resíduo de um modelo base por dia do mês.
Confirma se: o rendimento normalizado (ou o resíduo) dos dias 1–2 difere em mais de 3% da média dos dias vizinhos, com o mesmo sinal em pelo menos 70% dos meses testados.
Refuta se: a diferença média é menor que 1% ou o sinal é inconsistente (menos de 60% dos meses no mesmo sentido).
Tempo estimado: 2,5 h | Impacto: médio
Prioridade sugerida: 4. Afeta só alguns dias por mês, mas é um viés estrutural ligado ao relógio e fácil de corrigir (por exemplo, extrapolando a tendência de capacidade).
Observações: as migrações entre produtos significam que a série de uma unidade de previsão pode mudar de natureza sem mudança física. Isso pode explicar saltos do alvo que o modelo interpretaria como ruído. Quatro unidades encerram antes do fim da série (26, 41, 44, 47), e novas unidades surgem ao longo do período (a 68 começa em nov/2022).
