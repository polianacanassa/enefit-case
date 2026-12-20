# H13 — A radiação negativa é ruído de arredondamento e só ocorre perto de zero

Status: aprovada
Grupo: dados
Nível: A
Origem: fase 0 (F4): 41 a 61 mil valores de radiação levemente negativos em `forecast_weather.csv` (mínimo −0,77 Wh/m², contra máximos de 954) e 2 valores nulos.
Por que importa: Se for só ruído, basta truncar em zero e justificar. Se ocorrer de dia ou for grande, indica erro de acumulação da previsão e contamina atributos solares.
Como testar: Em `forecast_weather.csv` (`surface_solar_radiation_downwards`, `direct_solar_radiation`) e em `historical_weather.csv` (`shortwave_radiation`, `direct_solar_radiation`, `diffuse_radiation`): listar os valores negativos por coluna, por hora do dia e por magnitude; para cada um, tomar a radiação da mesma série nas horas vizinhas (±1 h). Depois, comparar a correlação radiação×produção por kW antes e depois de truncar em zero.
Confirma se: pelo menos 99% dos valores negativos têm magnitude de até 1 Wh/m², todos ocorrem em horas cuja vizinhança (±1 h) tem radiação de até 5 Wh/m², e truncar em zero muda a correlação com a produção por kW em menos de 0,001.
Refuta se: mais de 1% dos negativos têm magnitude acima de 1 Wh/m², ou algum ocorre com vizinhança diurna (radiação acima de 50 Wh/m²), ou truncar muda a correlação em 0,001 ou mais.
Tempo estimado: 30 min | Impacto: baixo
Prioridade sugerida: Verificação barata; faz parte da limpeza dos dados antes de qualquer atributo solar.
Observações: O histórico não foi inspecionado quanto a negativos nesta fase: o teste cobre as duas bases. Os 2 valores nulos da previsão entram na mesma contagem (tratamento: imputar pela hora vizinha ou descartar a linha, registrar a escolha).
