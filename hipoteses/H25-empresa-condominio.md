# H25 — Parte dos segmentos "empresa" tem perfil de consumo compatível com condomínio residencial

Status: aprovada
Grupo: físico/clientes
Nível: C
Origem: fase 0 (F26): a estatística oficial conta a eletricidade vendida a associações de apartamentos como consumo doméstico, mas para uma distribuidora o condomínio é pessoa jurídica; o subsídio solar de 2022 também atingiu associações de apartamentos.
Por que importa: Mudaria a leitura de empresa contra residência no modelo e nos relatórios. O resultado é uma compatibilidade de perfil, nunca uma prova de que um segmento é condomínio.
Como testar: Para cada segmento com `is_business=1` (condado × tipo de produto), calcular o perfil horário médio de consumo por tipo de dia (útil, sábado, domingo) e a razão consumo de fim de semana ÷ dia útil. Comparar com o perfil dos residenciais do mesmo condado (correlação do perfil horário médio) e com a mediana dos segmentos empresa.
Confirma se: pelo menos um segmento empresa tem correlação de perfil horário pelo menos 0,9 com o residencial do mesmo condado e razão fim de semana ÷ dia útil pelo menos 0,95, e ambos os valores o separam da mediana dos segmentos empresa. O resultado é descrito como "compatível com" a presença de condomínios residenciais entre as empresas, não como prova.
Refuta se: nenhum segmento empresa tem correlação de perfil horário pelo menos 0,8 com o residencial do mesmo condado. Entre os dois, inconclusivo.
Tempo estimado: 2 h | Impacto: baixo
Prioridade sugerida: Baixa: interpretação, não muda o modelo.
Observações: Os dados são agregados por segmento: não existe EIC por cliente, então o dado provavelmente não permite concluir mais que compatibilidade. Um segmento de empresas pode ter perfil residencial por outros motivos (poucas empresas pequenas, hotéis, escolas), e isso é uma explicação alternativa que o texto do relatório deve registrar.
