# PR-03 — Validação temporal e linha de base

> Nota de registro: o pedido original citava o requisito F21 em `hipoteses/decisoes.md`. O F21 está em
> `hipoteses/conciliacao.md` (linha da tabela de hipóteses só da fase 0), e a citação foi corrigida aqui.
> A seção "Hipóteses relacionadas" foi acrescentada pelo programador ao salvar a tarefa.

## Objetivo
Validação temporal que simula o relógio dos dados e linha de base.

## Escopo
Só em `src/validacao/`, `tests/` e `resultados/` (para o formato).

1. Leitura mínima própria do `train.csv` (descartando os 528 alvos nulos da troca de horário), para não
   depender do PR-02. O PR-04 troca essa leitura pela de `src/dados/`.
2. Janelas crescentes com cortes que incluam primavera e verão (requisito F21, `hipoteses/conciliacao.md`).
   Em cada janela, a previsão de D só usa o alvo até D-2.
3. Métricas: MAE geral, por `is_consumption` e por segmento; erro em euros = |erro_kwh| × preço €/MWh ÷ 1000
   (H14), com o preço de D usado só na avaliação, nunca como atributo.
4. Linha de base: mesma hora com lag de 168 h e com lag de 48 h. Registrar as duas e escolher a melhor.
5. Gravar as previsões da linha de base em `resultados/previsoes_baseline.parquet` com as colunas:
   `data, hora, condado, is_business, product_type, is_consumption, previsto_kwh, real_kwh, erro_kwh,
   preco_eur_mwh, erro_eur`. Esse é o formato que o PR-04 e o painel vão usar. O arquivo fica fora do Git;
   o formato fica documentado e testado.
6. Acrescentar ao `requirements.txt` só o que este PR usar.

## Critérios de aceite
- Teste que prova que nenhuma janela usa alvo posterior a D-2.
- Janelas cobrindo abr–set.
- Métricas reproduzíveis.
- Formato do item 5 validado por teste.

## Fora do escopo
Atributos de clima, modelo, painel.

## Hipóteses relacionadas
H14 (unidade do alvo: kWh), H02 (alvos nulos da troca de horário), F21 (validação com primavera e verão).
