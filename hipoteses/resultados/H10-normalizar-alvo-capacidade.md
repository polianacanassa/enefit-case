# Resultado — H10

Hipótese: [H10](../H10-normalizar-alvo-capacidade.md)
Script: [H10-normalizar-alvo-capacidade.py](../scripts/H10-normalizar-alvo-capacidade.py)
Veredito: REFUTADA (a versão literal e todas as variantes de B ficam abaixo do critério; a melhor variante empata com A)
Critério aplicado: Confirma se B reduz o MAE total em pelo menos 3% em pelo menos 3 das 4 janelas. Refuta se B não reduz o MAE total em pelo menos 3 das 4 janelas, ou reduz menos de 1% na média.
Tipo de teste: modelo/atributo, no relógio dos dados. Treino com alvos até (início da janela − 2 dias), foto de `client.csv` de D-2, clima de D pela previsão (rodada de D-1, `hours_ahead` 22–45), lags só de 48 h e 168 h.

Desenho executado: LightGBM (objetivo L2, 300 árvores, taxa 0,1, 63 folhas, sem ajuste, semente fixa), mesmos atributos nas duas versões (A: alvo em nível; B: alvo ÷ `installed_capacity` na produção e ÷ `eic_count` no consumo, previsão multiplicada de volta). Janelas definidas antes de ver os resultados: fevereiro, março, abril e maio de 2023 (as 4 últimas completas). Treino de cerca de 1,6 a 1,9 milhão de linhas, teste de 89 a 99 mil linhas por janela.

Evidência (MAE em kWh por unidade-hora, e redução relativa do MAE total em relação a A; positivo = B melhor):

| Janela | A (nível) | B | B_w | B_n | B_nw |
|---|---|---|---|---|---|
| 2023-02 | 37,95 | 116,78 (−207,7%) | 43,87 (−15,6%) | 57,72 (−52,1%) | 36,50 (+3,8%) |
| 2023-03 | 60,19 | 204,49 (−239,8%) | 64,59 (−7,3%) | 86,16 (−43,2%) | 59,61 (+1,0%) |
| 2023-04 | 70,26 | 296,36 (−321,8%) | 105,86 (−50,7%) | 104,21 (−48,3%) | 71,28 (−1,5%) |
| 2023-05 | 72,21 | 464,24 (−543,0%) | 114,63 (−58,8%) | 114,71 (−58,9%) | 70,49 (+2,4%) |
| Média | | −328,1% | −33,1% | −50,6% | +1,4% |
| Janelas com redução ≥3% | | 0 de 4 | 0 de 4 | 0 de 4 | 1 de 4 |

- **B (versão do desenho, lags em nível): refuta**, com MAE de 2 a 6 vezes o de A. O pior está na produção (MAE 159 a 832 contra 15 a 85 em A).
- **B_w** (B com peso de amostra igual ao denominador, sensibilidade pré-registrada): também refuta (−7% a −59%).
- **B_n e B_nw** (lags em escala normalizada, sensibilidade acrescentada depois da primeira leitura): B_n refuta (−43% a −59%); B_nw empata com A (+3,8%, +1,0%, −1,5% e +2,4%; média +1,4%) e só passa de 3% em 1 janela. O critério de refutação ("não reduz ≥3% em pelo menos 3 das 4 janelas") vale para as quatro versões.
- **Unidades novas** (menos de 12 meses de histórico no início da janela; 144 a 1.392 linhas por janela, nenhuma em abril): B é pior em todas as janelas; B_nw reduz o MAE em 7,1%, 72,6% e 6,7% nas três janelas com unidades novas, mas as amostras são pequenas. **Unidades antigas** têm o mesmo resultado do total.
- **Dias 1–2 do mês** (efeito da foto de D-2 defasada, H06): B_w reduz o MAE em 9,0% (março), 23,7% (abril) e 5,2% (maio), mas piora 16,3% em fevereiro; B_nw reduz 4,0%, 5,7%, 12,1% e 2,9% nas quatro janelas. O padrão é fraco e com n pequeno (2 dias por janela).
- **Produção × consumo:** a normalização pelo denominador prejudica a produção e é neutra a levemente favorável no consumo só com lags normalizados (B_nw: +5,0%, +2,1%, −10,4%, +1,5%).

Desvios do desenho:
- O desenho diz "mesmos atributos nas duas versões"; entendi como o mesmo conjunto de colunas (lags em nível), o que prejudica B porque a árvore não consegue dividir o lag pelo denominador. A leitura alternativa (lags normalizados em B) foi acrescentada depois da primeira execução e está identificada como sensibilidade 2; o veredito segue pela versão literal e não muda com ela.
- Treino congelado no início de cada janela, sem retreino diário. A defasagem do treino é igual em A e B, mas cresce ao longo do mês.
- Clima do condado 12 (sem estação no mapeamento) = média das 112 estações. Linhas sem foto de D-2, com alvo nulo (528) ou denominador zero são descartadas em A e B.
- O desenho pede "pelo menos 4 janelas"; usei exatamente 4, fixadas antes. Não repeti o teste com outra semente nem ajustei hiperparâmetros.
- Instalei lightgbm e scikit-learn num ambiente virtual fora do repositório, porque o ambiente não tem nenhuma biblioteca de modelagem. Não há arquivo de dependências no projeto.

Limitações:
- Uma só semente e hiperparâmetros fixos sem ajuste. Diferenças de ±2% (B_nw contra A) estão dentro do que o ruído de treino pode produzir; o teste não mede intervalo de confiança.
- O resultado mede o MAE em nível sobre todas as unidade-horas, dominado por poucas unidades grandes (consumo de empresas); um MAE ponderado de outra forma pode ordenar de outro jeito.
- Dados só vão até 2023-05-31: as quatro janelas são todas de fim de inverno e primavera. Outras estações não foram testadas.
- Unidades novas têm poucas linhas (1.392 em duas janelas); a melhora de B_nw nelas (até 72,6%) não é conclusiva.
- O teste não separa o efeito da normalização do efeito do peso e da escala dos lags (B, B_w, B_n, B_nw misturam esses três).

Implicação proposta: manter o alvo em nível como padrão do modelo base; normalizar só se vier acompanhado de lags normalizados e perda ponderada pelo denominador (B_nw), e mesmo assim tratar como alternativa empatada a ser retestada com mais sementes e mais janelas. Se aprovado, tarefa de PR: pipeline com as duas versões (A e B_nw) e avaliação por seis ou mais janelas, e mais janelas só para unidades novas, antes de decidir a arquitetura. H22 (modelos separados) não depende disso.
