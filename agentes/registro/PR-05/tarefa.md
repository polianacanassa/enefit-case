# PR-05 — Análises de negócio

## Objetivo
Perguntas de negócio além da previsão de consumo (item 2 do enunciado), para líderes de negócio.

## Escopo
`analises/` e `tests/` (se houver função reutilizável).

1. `analises/negocio.md` com uma seção por pergunta, cada uma com 1 número forte, 1 figura salva em
   `analises/figuras/` e a fonte (hipótese ou script):
   a. Produção solar e risco: razão produção/consumo de 42% (mai/22) para 91% (mai/23) e o perfil hora a
      hora de compra e venda (H20).
   b. Efeito do tempo: temperatura no consumo (H18, H24) e neve na produção (H04).
   c. Consumo descontado do autoconsumo: queda de 40% a 56% nas horas de sol em dia claro (H16).
   d. Empresas contra residências: sazonalidade do consumo por ponto e queda do consumo empresarial.
   e. Crescimento da capacidade instalada (de 70,7 para 148,2 MW) e das saídas de contrato (H06).
   f. Preço: picos mantidos (H15) e concentração do custo nas horas caras, com a ressalva do período
      calmo (H08).
2. Uma seção final "Erro em euros por hora do dia", deixada como pendente, para preencher com
   `resultados/previsoes_modelo.parquet` quando o PR-04 entrar.

## Critérios de aceite
- Todo número rastreável a uma hipótese, script ou resultado.
- Nada de `data/` no Git.
- Linguagem para leigos.

## Fora do escopo
Código do pipeline, modelo, painel.
