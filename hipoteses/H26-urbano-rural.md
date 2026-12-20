# H26 — Condados urbanos têm perfil de consumo diferente dos rurais, e o grupo urbano/rural é um atributo útil

Status: aprovada
Grupo: físico/clientes
Nível: C
Origem: fase 0 (F27): pesquisa sobre diferenças entre cidade e campo (aquecimento, renda, acesso).
Por que importa: Se o perfil difere, o condado (ou o grupo urbano/rural) é uma variável de perfil; se não, o `county` pode ser tratado de forma mais simples.
Como testar: Definir três grupos, conforme `county_id_to_name_map.json`: urbano = HARJUMAA (id 0, Tallinn) e TARTUMAA (id 11, Tartu); Ida-Viru = IDA-VIRUMAA (id 2, região industrial do xisto), grupo próprio e separado do rural; rural = demais condados, exceto UNKNOWN (id 12). Para residenciais, calcular o perfil horário médio de consumo por ponto, por tipo de dia e por estação (inverno e verão), e a distância entre perfis (1 − correlação de Pearson). Comparar as distâncias urbano×rural, Ida-Viru×rural e urbano×Ida-Viru com as distâncias entre pares de condados rurais. Em seguida, medir o ganho de MAE de consumo ao incluir o grupo (três níveis) como atributo, em validação temporal.
Confirma se: a distância urbano×rural é maior que a maior distância entre pares de condados rurais, em ambas as estações, e o atributo de grupo (urbano, Ida-Viru, rural) reduz o MAE de consumo residencial em pelo menos 1%. A distância de Ida-Viru é reportada em separado e não entra neste critério.
Refuta se: a distância urbano×rural é menor ou igual à mediana das distâncias entre pares de condados rurais, e o ganho de MAE do atributo de três níveis é menor que 0,5%.
Tempo estimado: 2 h | Impacto: baixo
Prioridade sugerida: Baixa: refinamento de atributo.
Observações: Ida-Viru é um só condado e tem composição industrial própria; por isso fica fora do grupo rural, e só o atributo de três níveis a captura. Só 16 condados e dois urbanos: poucos pontos para generalizar; a diferença pode vir de composição (capacidade, tipo de contrato) e não de urbanização. Usar `county` como variável categórica direta pode capturar o mesmo efeito.
