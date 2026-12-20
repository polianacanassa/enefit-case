# H17 — Alguns segmentos rendem de forma sistemática abaixo do esperado para a radiação que receberam

Status: aprovada
Grupo: físico/clientes
Nível: C
Origem: fase 0 (F9): pergunta de negócio sobre a manutenção dos painéis. Nos dados agregados, a falta de manutenção de um cliente se perde na média; só o efeito sistemático por segmento pode aparecer.
Por que importa: Pergunta de negócio (quem rende abaixo do esperado) e possível atributo de eficiência por segmento. Se confirmada, vale um fator por segmento no modelo de produção.
Como testar: Rendimento normalizado por segmento: produção por kW instalado (foto de D-2) dividida pela radiação medida média do condado, em dias de céu claro de abril a setembro (sem neve). Comparar cada segmento com a mediana dos segmentos no mesmo mês, excluindo meses em que a capacidade do segmento mudou mais de 10% (H06).
Confirma se: pelo menos 10% dos segmentos (7 dos 69) têm rendimento normalizado pelo menos 15% abaixo da mediana, do mesmo lado em pelo menos 70% dos meses avaliados.
Refuta se: menos de 5% dos segmentos (menos de 4 dos 69) satisfazem esse critério. Entre 5% e 10%, o resultado é inconclusivo.
Sequência: depende de H04. Só roda se H04 confirmar, porque a neve precisa estar isolada antes de atribuir rendimento baixo a manutenção.
Tempo estimado: 3 h | Impacto: médio
Prioridade sugerida: Baixa: pergunta de negócio, não bloqueia o modelo.
Observações: Segmentos com orientação de painel diferente ou sombreamento rendem diferente sem falta de manutenção; o dado agregado não separa. Os dados cobrem 20 meses, então degradação (F11, fora da lista) não é testável aqui. Dependência de capacidade registrada mensalmente (H06) limita a precisão.
