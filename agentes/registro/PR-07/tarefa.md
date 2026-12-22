# PR-07 — Job do dia D: o modelo volta a rodar no compose

## Objetivo
`DIA_D=2023-05-30 docker compose up --build` gera `resultados/previsoes_modelo.parquet` e o painel mostra as fontes
`baseline` e `modelo`.

## Origem
Diagnóstico de 22/12, feito pela sessão principal sem alterar arquivos: o painel subia só com a fonte `baseline`.
O PR-06 (job) foi feito antes do PR-04 (modelo) e testado só com um módulo falso; o contrato do modelo mudou depois.
Quatro falhas em sequência:

1. `src/modelo/__init__.py` não exporta `treinar` nem `prever`: `AttributeError` no job.
2. A imagem `python:3.12-slim` não tem `libgomp.so.1`, exigida pelo LightGBM.
3. O job passa os CSVs brutos (`DADOS_DIR`) ao modelo, que lê os Parquet tratados (`PROCESSADO_DIR`).
4. O job chama `prever(objeto, dia)`; a assinatura é `prever(dia, modelo)`.

E o `depends_on` do painel só esperava o job iniciar, o que escondia a falha.

## Escopo
`src/modelo/__init__.py`, `scripts/job.py`, `Dockerfile`, `docker-compose.yml`, `tests/`, README seção "Como rodar".

1. `modelo` exporta `treinar` e `prever`.
2. O Dockerfile instala `libgomp1`.
3. O job passa `PROCESSADO_DIR` para `treinar`.
4. O job chama `prever(D, modelo)`; os módulos falsos dos testes passam a seguir essa assinatura.
5. Teste do job com o pacote `modelo` real, sem módulo falso.
6. `docker-compose.yml`: o painel usa `depends_on` com `condition: service_completed_successfully`.

## Critérios de aceite
- Com `DIA_D` definido, `scripts/job.py` termina com código 0 e grava `previsoes_modelo.parquet` no formato de
  `resultados/FORMATO.md`, só com o dia D.
- O treino continua cortado em D-2, e o corte continua calculado pelo job.
- O painel lista `baseline` e `modelo`.
- O teste com o pacote real falha no código anterior a este PR.
- O painel só sobe se o job terminar com sucesso.
- Sem `DIA_D`, o comportamento não muda: só a linha de base.

## Fora do escopo
Mudar atributos, hiperparâmetros ou métricas do modelo; o formato de `DIA_D` (xfail registrados no PR-06). A mensagem
para `DIA_D` fora do período dos dados entrou no escopo na revisão 1.

## Hipóteses relacionadas
Nenhuma. O PR não muda tratamento, atributo nem modelo.

## Revisão 1 (decisão da responsável, depois da verificação e do QA)
Corrigir todas as ressalvas da verificação e do QA, mais um teste frágil visto na implementação.

1. `DIA_D` fora do período dos dados: mensagem clara com o período aceito, sem traceback (o painel continua sem subir).
2. Painel: o período segue a fonte escolhida.
3. README: exemplo com `DIA_D=2023-05-30`.
4. README: contrato e estado da integração do job com o modelo.
5. README: o job descrito com o passo do modelo.
6. Uma nova rodada do job não deixa no painel o `previsoes_modelo.parquet` da anterior.
7. Painel: separar "sem preço" de "sem real", inclusive no gráfico.
8. Avisar quando falta a previsão do tempo.
9. Teste que roda job, tratamento real e modelo real juntos.
10. Vulnerabilidades em `lightgbm` e `pillow`: sem versão corrigida; registrar e impedir o uso do caminho vulnerável.
11. Teste do painel que dependia do conteúdo de `resultados/`.
