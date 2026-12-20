# Como a fase 0 foi executada

Registro do método da pré-exploração, para que a conciliação com o pesquisador possa ser lida com o contexto certo.

## Ambiente

- Caude.ai, fora do repositório, com o objetivo de ter maior condução do que estava sendo explorado (uso de LLM para acelerar pesquisa e comparação).
- Modelo: Claude Opus 5.5 (esforço: alto)
- Período: 17 a 19/12/2026.
- Tokens: não medidos.

## Insumos

- Enunciado do case e regras da competição.
- Zip da competição "Enefit – Predict Energy Behavior of Prosumers" (kaggle).
- Pesquisas sobre mercado de energia, prosumidores e comportamento de consumo de energia na Estônia.

## Instrução inicial

Em resumo: atuar como cientista de dados; começar pela exploração e pelo raciocínio, não pelo código.

## Como a exploração andou

1. Varredura de cada base: estrutura, contagens, nulos, anomalias e alinhamento entre tempo e alvo.
2. Entendimento do mercado: leilão do dia seguinte, intradiário, desbalanço e formação de preço.
3. Pesquisa dirigida sobre o comportamento de consumo na Estônia (aquecimento, chuveiro, fogão, indústria, estação, renda e região), por pedido explícito da autora.
4. Lista de 27 hipóteses, com origem e motivo de cada uma, sem nenhum teste.

## O que a fase 0 não fez

- Nenhuma hipótese foi testada.
- Os números da varredura (por exemplo, a correlação entre radiação e produção por deslocamento) são observações iniciais, não testes com critério definido antes.

## Diferença em relação ao pesquisador

O pesquisador rodou sozinho, numa única rodada, sem diálogo e sem ler a fase 0. A fase 0 teve direção humana contínua, inclusive sobre consumo. Essa diferença é uma das explicações candidatas para a cobertura menor de consumo na lista do pesquisador (ver `hipoteses/conciliacao.md`).
