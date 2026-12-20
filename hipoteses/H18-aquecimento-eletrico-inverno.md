# H18 — O consumo residencial de inverno é puxado por aquecimento elétrico

Status: aprovada
Grupo: físico/clientes
Nível: A
Origem: fase 0 (F12): o consumo residencial por ponto de medição é 4 a 5 vezes maior no inverno do que no verão; os prosumidores provavelmente moram em casas fora do aquecimento distrital.
Por que importa: Se confirmada, a temperatura é a variável central do consumo residencial e entra no modelo pela previsão de D; se refutada, o consumo de inverno vem de outro fator (por exemplo, luz e dias curtos) e a prioridade de atributos muda.
Como testar: Para residenciais (`is_business=0`), em novembro a março, regredir o consumo diário por ponto de medição na temperatura média diária do condado (`historical_weather.csv`, passo explicativo com temperatura medida de D), separando por tipo de dia. Repetir em junho a agosto como controle. Medir R² e a variação do consumo por °C como fração do consumo médio de inverno. No modelo (passo preditivo), a temperatura só pode vir de `forecast_weather.csv` (`hours_ahead` 22–45).
Confirma se: em novembro a março o R² da regressão é pelo menos 0,5, a inclinação é negativa (mais frio, mais consumo) e vale pelo menos 3% do consumo médio de inverno por °C, e a inclinação em junho a agosto é menos de um terço da de inverno.
Refuta se: o R² em novembro a março é menor que 0,2 ou a inclinação vale menos de 1% do consumo médio por °C.
Sequência: roda primeiro. H24 (F25, não linearidade) só roda se esta hipótese confirmar.
Tempo estimado: 2 h | Impacto: alto
Prioridade sugerida: Alta: define o atributo mais importante do consumo.
Observações: Não distingue aquecimento elétrico de iluminação em dias curtos nem bomba de calor de aquecedor resistivo. Ver H24 (não linearidade) para a forma da relação.
