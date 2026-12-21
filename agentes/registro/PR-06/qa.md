# QA — PR-06

Veredito: APROVADO COM RESSALVAS

HEAD testado: `4b02a1b6f0109a20d7c09c2cdf47f90b8fe3da19` (branch `claude/amazing-mendel-r5030k`, após `git fetch origin`).
Teste: `tests/funcionais/test_pr06_funcional.py` (62 testes: 57 passam, 5 xfail estritos que documentam achados). Tempo: cerca de 60 s, incluindo o job real sobre `data/extraido/` (tratamento + linha de base) e o painel sobre a baseline real. Saídas do job foram para diretório temporário, não para `resultados/`.

## Critérios de aceite
| Critério | Teste | Resultado |
|---|---|---|
| `docker compose up` do zero sobe job e painel | `docker compose config` válido; testes estáticos do compose (dois serviços, `depends_on`, sem `env_file`, painel RO, `127.0.0.1`, `pull_policy: never`); job real em subprocesso (`test_job_real_*`); painel com AppTest | PARCIAL: daemon Docker não estava ativo (`/var/run/docker.sock` ausente) e o build com apt é bloqueado no ambiente. Subida real de containers NÃO verificada por mim (a verificação do PR registra a variante sem apt) |
| Job baixa só se `data/` vazio, trata, roda baseline, grava `previsoes_baseline.parquet` no formato | `test_job_real_termina_e_nao_baixa...`, `..._trata_antes_da_baseline...`, `..._baseline_no_formato_e_contagens_de_referencia`, `test_job_data_vazio_baixa_uma_vez`, `test_baixar_rejeita_dados_dir_fora_do_padrao` | Passou. Referências conferidas: 1.362.340 linhas, 2.990 sem preço, MAE e erro em € iguais a `baseline_metricas.json`, 16 condados incluindo o 12, `validar_formato` ok |
| Gancho do modelo só com `src/modelo/` e DIA_D; `treinar(dados_dir, ate)` com `ate = D-2`; rejeita formato inválido | `test_job_real_gancho_do_modelo_corte_d_menos_2` (D=2023-05-10 -> ate 2023-05-08), `test_modelo_recebe_ate_...` (3 datas, inclusive troca de horário), `test_sem_dia_d_modelo_existente_nao_roda`, `test_modelo_fora_do_formato...`, `..._chave_duplicada_ou_hora_duplicada...`, `..._erro_eur_inconsistente...` | Passou. Modelo inválido não grava `previsoes_modelo.parquet` |
| Painel abre com a linha de base real | `test_painel_com_a_baseline_real_bate_com_o_json` (MAE, erro em € com e sem pico, linhas, 2.990 sem preço) | Passou |
| Painel: filtros condado, segmento, consumo/produção, período | `test_painel_filtro_condado/segmento/consumo_producao/periodo`, comparados com cálculo independente em pandas | Passou |
| Painel: gráfico, MAE, erro em € com e sem 4.000 €/MWh, comparação modelo x baseline | `test_painel_metricas_batem...`, `..._com_hora_de_pico_mostra_total_com_e_sem`, `..._comparacao_modelo_x_baseline_nas_linhas_em_comum`, `..._seleciona_modelo_por_padrao...` | Passou |
| Aviso sem resultados, arquivo corrompido, filtro sem linhas | `test_painel_sem_resultados_avisa`, `..._pasta_inexistente...`, `..._arquivo_corrompido_vira_aviso`, `..._parquet_sem_colunas...`, `..._filtro_sem_linhas_avisa` | Passou |
| Nenhum segredo no repositório nem na imagem; container sem root | `test_nenhum_segredo_literal_no_repositorio`, `test_env_nao_versionado...`, `test_dockerfile_usuario_nao_root...`, `test_dockerignore_exclui_o_essencial`, `test_job_nao_vaza_o_token_na_saida` | Passou na análise estática. Conteúdo da imagem construída NÃO verificado por mim (sem daemon) |
| Sem token: mensagem clara, sem traceback | `test_sem_token_mensagem_pede_kaggle_api_token_sem_traceback` | Passou |

## Casos extremos
| Caso | Comportamento esperado | Obtido | Passou? |
|---|---|---|---|
| Segmento sem histórico (aparece nos últimos dias) | filtro por segmento e período corretos; período anterior dá "Nenhuma linha" | conforme | Sim |
| Segmento que some | período posterior sem quebrar, contagem correta | conforme | Sim |
| Dia de troca de horário, hora 3 ausente | painel não inventa linha; gráfico sem o ponto | conforme | Sim |
| Hora 3 duplicada | job rejeita (chave duplicada); modelo não grava | job rejeita. O painel NÃO valida duplicata e a conta (só ocorre se alguém colocar o parquet à mão) | Sim (job) / observação (painel) |
| Condado 12 (sem estação) | aparece como opção e filtra | conforme | Sim |
| Preço negativo | erro em € líquido (sinal preservado) e legenda explica | conforme | Sim |
| Pico de 4.000 €/MWh | total com e sem a hora; com > sem | conforme | Sim |
| Linhas sem preço (todas ou só o último dia) | fora do erro em €, MAE em kWh usa todas, contagem na legenda, sem quebrar | conforme | Sim |
| Primeiros dias sem dados de cliente | tocados pelo PR-02/03, não pelo job; a baseline real roda ponta a ponta | conforme | Sim |
| Previsão do tempo ausente para um condado | fora do código deste PR (só entra no modelo, que não existe) | não aplicável | n/a |
| `DIA_D=""` (valor que o compose passa quando a variável não existe) | modelo não roda, mensagem informativa, código 0 | conforme | Sim |
| `DIA_D="   "`, `ontem`, `2023-13-45` | erro claro, código 1 | conforme | Sim |
| `DIA_D=today` | recusar | aceito; vira a data de hoje, `ate`=hoje-2, sem aviso | Não (achado 1) |
| `DIA_D=NaT` | recusar com mensagem | `AttributeError: 'NaTType' object has no attribute 'normalize'` (traceback) | Não (achado 2) |
| `DIA_D=05/06/2023` | recusar (ambíguo) | aceito como 6 de maio, `ate`=2023-05-04, sem aviso | Não (achado 3) |
| `DIA_D=20230605` | recusar (fora de AAAA-MM-DD) | aceito | Não (achado 3) |
| `DIA_D=2023-05-10 15:30` | recusar ou avisar | aceito; hora descartada sem aviso | Não (achado 3) |

## Achados (nenhum corrigido)
1. (baixo) `DIA_D=today` é aceito silenciosamente. Perigoso para o relógio dos dados: o corte `ate` passa a depender da data da máquina.
2. (baixo) `DIA_D=NaT` gera traceback (`AttributeError`), o que contradiz a docstring do job ("Erros esperados saem como mensagem e código 1, sem traceback"). `pd.Timestamp("NaT")` não levanta `ValueError`, e `rodar_modelo` só captura `ValueError`.
3. (baixo) A docstring e o README dizem AAAA-MM-DD, mas o job usa `pd.Timestamp(dia)` e aceita `05/06/2023` (lido como mês/dia), `20230605` e data com hora. Sugestão: `datetime.strptime(dia, "%Y-%m-%d")` ou `date.fromisoformat`. Os testes xfail estritos (`strict=True`) passam a falhar quando for corrigido, e a marca deve sair.
4. (info) O painel não valida chave única nem ordem do parquet (só o job valida). Aceitável porque o job é o único produtor.
5. (info) Subida real de `docker compose up` e conteúdo da imagem não verificados nesta rodada (daemon inativo, apt bloqueado). Ficam para o QA final, no ambiente com Docker.

Os achados 5 a 10 da verificação são pendências aceitas e não foram reportados aqui.

## Usabilidade e README (modo final)
Não se aplica neste modo PR. As conferências estáticas do README (comandos, `.env.example`, `DIA_D`, `127.0.0.1`, `docker compose down -v`) passaram. O cronômetro do "do zero até rodando" fica para o modo final.
