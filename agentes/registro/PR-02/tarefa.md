# PR-02 — Leitura e tratamento das bases

## Objetivo
Leitura e tratamento das bases, aplicando `hipoteses/decisoes.md`.

## Escopo
Só em `src/dados/`, `tests/` e `docs/tratamento.md` (mais `requirements.txt` e este registro).

1. Leitura de cada CSV de `data/extraido/` e saída tratada em Parquet em `data/processado/` (fora do Git).
2. Tratamentos de `hipoteses/decisoes.md`:
   - descartar os 528 alvos nulos da troca de horário (H02);
   - alinhamento de preço conforme H02;
   - histórico como UTC+3 fixo convertido para Europe/Tallinn (H01);
   - radiação prevista truncada em zero (H13);
   - chaves duplicadas da previsão;
   - coordenadas arredondadas antes do mapeamento estação → condado;
   - condado 12 sem estação.
3. Tabela de calendário com feriados (biblioteca `holidays`, EE) e o atributo de neve conforme o resultado da H04.
4. Função que, para um dia D, devolve só o que está disponível às 11h de D-1, conforme a tabela do `CLAUDE.md`.
5. `docs/tratamento.md`: por base, o que foi feito, a decisão de origem e a contagem de linhas afetadas
   (inclusive as linhas deslocadas pela conversão de fuso e as afetadas na troca de horário).
6. `requirements.txt` com as dependências usadas.

## Critérios de aceite
- Contagens batem com os resultados das hipóteses (528 nulos; cerca de 448 linhas nas trocas de horário).
- Teste que prova que a função do item 4 não usa informação posterior às 11h de D-1.
- Nenhuma junção duplica linhas.
- Nada de `data/` no Git.

## Fora do escopo
Lags e graus-dia (PR-04), validação (PR-03), painel.

## Hipóteses relacionadas
H01, H02, H27, H13, H03, H04, H11 (ver `hipoteses/decisoes.md`).
