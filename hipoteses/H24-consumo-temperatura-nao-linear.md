# H24 — A relação entre consumo residencial e temperatura é não linear, e faixas de temperatura reduzem o erro

Status: aprovada
Grupo: físico/clientes
Nível: B
Origem: fase 0 (F25): pesquisa sobre bomba de calor em frio extremo (eficiência cai) e lenha como complemento, que sugerem saturação ou inversão do efeito nos extremos.
Por que importa: Se a relação é não linear, o modelo precisa de faixas de temperatura ou uma forma flexível; se é linear, graus-dia simples bastam.
Como testar: Para residenciais, consumo diário por ponto de medição versus temperatura média diária do condado, em todo o ano. Ajustar (A) um modelo linear em graus-dia (base 15 °C) e (B) um modelo com faixas (abaixo de −10 °C; −10 a 0; 0 a 10; acima de 10) ou spline. **Controle (acrescentado no portão do nível A, ver Registro de mudança):** os dois modelos incluem a duração do dia (horas entre nascer e pôr do sol na latitude do condado, calculada pela data) como variável de controle, de modo que a inclinação por faixa de temperatura é medida com a duração do dia constante. Validação temporal (treino até D-2, temperatura de D pela previsão) para o MAE; para a forma, comparar as inclinações por faixa em ajuste na amostra toda.
Confirma se: o MAE do modelo com faixas é pelo menos 3% menor que o linear, e a inclinação (consumo por °C) na faixa abaixo de −10 °C difere em pelo menos 30% da inclinação na faixa de 0 a 10 °C.
Refuta se: o ganho de MAE é menor que 1% e as inclinações das faixas diferem em menos de 15%.
Sequência: depende de H18. H18 confirmou (resultado em `resultados/H18-aquecimento-eletrico-inverno.md`) e a H24 foi liberada no portão do nível A; ver `decisoes.md`.
Tempo estimado: 2 h | Impacto: médio
Prioridade sugerida: Média: refina H18.
Observações: Dois invernos de dados têm poucos dias abaixo de −10 °C, então a faixa extrema pode ser instável; o critério de inclinação exige a faixa ter pelo menos 15 dias. Resultado intermediário é inconclusivo.

## Registro de mudança

- 2026-12-20, portão do nível A: acrescentado o controle de duração do dia ao desenho (campo "Como testar"). Motivo: o resultado da H18 não separa temperatura de duração do dia (as duas andam juntas ao longo do inverno), e a duração do dia é um confundidor do consumo de inverno. Os critérios "Confirma se" e "Refuta se" não foram alterados. A mudança foi feita antes de qualquer execução da H24.
