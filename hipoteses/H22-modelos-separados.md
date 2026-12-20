# H22 — Modelos separados para produção e consumo funcionam melhor que um modelo único

Status: aprovada
Grupo: modelagem
Nível: B
Origem: fase 0 (F20): produção e consumo têm causas diferentes (sol contra hábito e temperatura).
Por que importa: Define a arquitetura do modelo: um ou dois modelos. O consumo é alvo obrigatório do case, então o resultado deve ser reportado separadamente para consumo e produção.
Como testar: Mesma validação temporal no relógio de D-1 às 11h (treino até D-2, clima de D pela previsão), mesmas observações, atributos e esforço de ajuste: (A) um modelo único com `is_consumption` como atributo; (B) dois modelos, um por alvo. Janelas mensais: pelo menos 4 meses de 2023. Reportar MAE total, MAE de consumo e MAE de produção por janela.
Confirma se: B reduz o MAE total em pelo menos 3% em pelo menos 3 das 4 janelas, sem piorar o MAE de consumo em mais de 1% em nenhuma janela.
Refuta se: B melhora o MAE total em menos de 1% na média, ou piora em 2 ou mais janelas.
Tempo estimado: 3 h | Impacto: médio
Prioridade sugerida: Média: decisão de arquitetura que pode ser tomada junto com H10.
Observações: Um modelo único pode aproveitar a estrutura compartilhada (capacidade, calendário, ver H10 e H16); o ganho de B pode vir só do ajuste de hiperparâmetros por alvo. O orçamento de ajuste igual entre A e B é parte do critério.
