# Resultado — H03

Hipótese: [H03](../H03-cobertura-espacial-clima.md)
Script: [H03-cobertura-espacial-clima.py](../scripts/H03-cobertura-espacial-clima.py) (usa [comum_nivel_b.py](../scripts/comum_nivel_b.py))
Veredito: REFUTADA (a melhor versão, C, reduz o MAE agregado em 2,24%, abaixo do limite de 3%)
Critério aplicado: Confirma se B ou C reduz o MAE de produção em pelo menos 3% em relação a A no agregado, sem piorar mais de 3% em nenhum condado com 3 ou mais pontos. Refuta se nenhuma das versões B ou C reduz o MAE agregado em 3% ou mais.
Tipo de teste: modelo/atributo, no relógio dos dados (treino com alvo até início da janela − 2 dias, foto de client de D-2, clima de D só da previsão com `hours_ahead` 22–45). Decisões do portão aplicadas: radiação prevista truncada em zero; modelo em nível com capacidade como atributo. O histórico de clima não entra neste teste.

Desenho executado (fixado antes de ver resultados): LightGBM (L2, 300 árvores, taxa 0,1, 63 folhas, subamostra 0,8 de linhas e de colunas), média de 3 sementes, sem ajuste. Versões de clima: **A** média dos pontos mapeados ao condado; **B** média ponderada por distância inversa dos k = 4 pontos mais próximos do centróide dos pontos do condado; **C** A + média nacional dos 112 pontos. Condado 12 (sem ponto) recebe a média nacional em todas. Janelas: março, abril e maio de 2023.

Evidência (MAE de produção em kWh por unidade-hora; ~1,0 milhão de linhas de produção na tabela, 46 a 50 mil linhas de teste por janela):

| Janela | A | B | C | B vs A | C vs A |
|---|---|---|---|---|---|
| 2023-03 | 38,27 | 38,36 | 38,28 | −0,24% | −0,02% |
| 2023-04 | 69,97 | 71,08 | 68,67 | −1,59% | +1,86% |
| 2023-05 | 81,67 | 82,51 | 78,74 | −1,03% | +3,58% |
| **Agregado** | **63,28** | **63,95** | **61,86** | **−1,07%** | **+2,24%** |

- **B (ponderação por vizinhos) piora** em todas as janelas, com −1,07% no agregado.
- **C (A + média nacional) melhora**, mas 2,24% no agregado (3,58% só em maio, −0,02% em março), abaixo do limite de 3%. Nenhuma versão chega a 3%, então a hipótese é refutada.
- **Por condado, com 3 ou mais pontos** (0, 2, 3, 4, 5, 7, 9, 10, 11, 14, 15): B varia de −2,70% (condado 0) a +1,76% e C de +0,24% (condado 10) a +4,71%. Nenhum condado piora mais de 3% com B ou C, então a segunda parte do critério de confirmação seria cumprida; a primeira (3% no agregado) não.
- **Condado 12** (sem ponto, média nacional em todas as versões): B +3,74% e C +0,49%, mas ele é pequeno (MAE 17,7) e não há clima local para comparar.
- **Ruído entre sementes:** o MAE de uma só semente varia de 1% a 2% em torno da média (por exemplo, abril A: 70,60–71,00), do mesmo tamanho que os ganhos de B e de C; a média de 3 sementes reduz mas não elimina esse ruído.

Desvios do desenho:
- O desenho pede "pelo menos 3 meses de validação de primavera/verão de 2023": usei março, abril e maio (os únicos meses disponíveis), com treino congelado no início de cada janela, sem retreino diário.
- "No agregado" foi definido como o MAE sobre todas as linhas de produção das 3 janelas, fixado antes de rodar. k = 4 (o exemplo do desenho).
- Hiperparâmetros com subamostragem (0,8 de linhas e de colunas) e 3 sementes, para estimar o ruído; o desenho não fixa o algoritmo.
- Condados 1, 8 e 13 têm um único ponto mapeado; em B eles recebem os 4 pontos mais próximos do próprio ponto.

Limitações:
- O ganho de C pode vir só de suavizar ruído (efeito de ensemble), e não de informação espacial, como a hipótese já observa. O teste não separa as duas causas.
- O ganho de C (2,24%) está na faixa do ruído entre sementes (1% a 2%) e depende muito do mês (−0,02% a +3,58%). Com 3 janelas e uma amostra pequena de nuvens, o resultado é instável; o critério de 3% fica no limite do que o teste distingue.
- Capacidade não é georreferenciada, então a ponderação por capacidade não foi possível (observação da hipótese).
- A comparação não mede o efeito sobre o consumo, só sobre a produção.

Implicação proposta: manter o clima por condado (versão A) como padrão. Se for desejado testar a média nacional (C) de novo, vale repetir com mais janelas e mais sementes antes de qualquer decisão, porque 2,24% é pequeno frente ao ruído. A ponderação por vizinhos (B) não compensa. Não bloqueia as hipóteses seguintes.
