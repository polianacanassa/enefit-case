# Resultado — H22

Hipótese: [H22](../H22-modelos-separados.md)
Script: [H22-modelos-separados.py](../scripts/H22-modelos-separados.py) (usa [comum_nivel_b.py](../scripts/comum_nivel_b.py))
Veredito: INCONCLUSIVA (ganho médio de 3,17%, mas só 2 das 4 janelas chegam a 3%; B nunca piora)
Critério aplicado: Confirma se modelos separados reduzem o MAE total em pelo menos 3% em pelo menos 3 de 4 janelas. Refuta se a redução média é menor que 1% ou se B piora em 2 ou mais janelas. Fora disso, inconclusiva.
Tipo de teste: modelo, no relógio dos dados (treino congelado no início da janela, alvos até D-2, cliente de D-2, clima previsto de D-1), janelas de fev a mai de 2023.

Desenho executado: **A** = um modelo único com `is_consumption` como atributo; **B** = dois modelos (consumo e produção) com os mesmos hiperparâmetros por modelo (LightGBM, 300 árvores, taxa 0,1, 63 folhas, 3 sementes na média).

## Evidência

| Janela | MAE total A | MAE total B | Ganho de B | Ganho consumo | Ganho produção |
|---|---|---|---|---|---|
| 2023-02 | 37,144 | 35,863 | +3,449% | +3,63% | +2,71% |
| 2023-03 | 59,476 | 56,711 | +4,648% | +3,92% | +6,04% |
| 2023-04 | 70,393 | 68,362 | +2,885% | +4,27% | +1,53% |
| 2023-05 | 70,139 | 68,939 | +1,711% | +3,91% | +0,14% |

- Ganho médio de B no MAE total: **+3,17%**. Janelas com ganho ≥3%: **2 de 4** (fev e mar); confirmar exige 3 de 4.
- Janelas em que B piora: **0**. Ganho médio acima de 1%. Nenhuma condição de refutação se cumpre.
- Faixa entre sementes (fev): A 37,91 a 38,18 e B 36,65 a 37,04; ruído de cerca de 1%, comparável ao ganho nas janelas de abr e mai.
- O ganho em consumo é estável (3,6% a 4,3%); o ganho em produção é irregular (de 0,1% a 6,0%).

Desvios do desenho:
- Nenhum no critério ou nas janelas. As 3 sementes estão nos dois lados.

Limitações:
- B tem duas vezes 300 árvores no total e A tem 300; a capacidade total difere, sem ajuste de hiperparâmetros em nenhum dos lados. Parte do ganho pode vir de capacidade, e não da separação.
- Um único ano de janelas (fev a mai de 2023), dentro do ruído de sementes em duas janelas.
- O MAE total mistura consumo e produção, e o consumo domina em kWh.

Implicação proposta: o dado não distingue o ganho da separação do ganho de capacidade. Uma comparação com A de 600 árvores ou com A ajustado separaria os dois efeitos; seria uma nova hipótese, a aprovar no portão. Até lá, manter a escolha da arquitetura em aberto e não registrar H22 como evidência a favor de dois modelos.
