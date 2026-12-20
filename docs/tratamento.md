# Tratamento das bases (PR-02)

Código: `src/dados/`. Testes: `tests/test_dados_*.py`. Decisões de origem: [`hipoteses/decisoes.md`](../hipoteses/decisoes.md).

```bash
pip install -r requirements.txt
PYTHONPATH=src python -m dados.pipeline --entrada data/extraido --saida data/processado   # ~20 s
python -m pytest
```

A saída vai para `data/processado/` (Parquet, fora do Git, como `data/extraido/`). O pipeline também grava
`data/processado/contagens.json` com todos os números abaixo. Os testes de integração (`tests/test_dados_integracao.py`)
conferem esses números e só rodam se a pasta existir; um teste falha se a saída gravada for de outra versão do código
(`codigo.sha256` em `contagens.json`), então rode o pipeline de novo depois de mexer em `src/dados/`.

## Contagens por base

| Base | Linhas lidas | Tratamento | Linhas afetadas | Linhas gravadas | Decisão |
|---|---|---|---|---|---|
| `train.csv` → `alvo` | 2.018.352 | descarta `target` nulo | **528** descartadas (126 em 31/10/2021, 134 em 27/03/2022, 136 em 30/10/2022, 132 em 26/03/2023; todas às 03:00) | 2.017.824 | decisão 3 (H02) |
| `client.csv` → `cliente` | 41.919 | só confere chave única | 0 | 41.919 | — |
| `gas_prices.csv` → `gas` | 637 | só confere chave única e `origin_date` = `forecast_date` − 1 dia | 0 | 637 | — |
| `electricity_prices.csv` → `precos` | 15.286 | soma 1 h ao `forecast_date` e ao `origin_date` (colunas `datetime_local` e `origin_local`), o ano todo | **15.286** deslocadas; 2 horas ausentes na primavera (02h CET de 27/03/2022 e 26/03/2023); 2 linhas `hora_troca` no outono | 15.286 | decisão 3 (H02) e H27 |
| `historical_weather.csv` → `historico` | 1.710.802 | rótulo UTC+3 fixo convertido para Europe/Tallinn; `datetime_rotulo` guarda o original; hora repetida do outono mantida e sinalizada | **790.274** deslocadas (46,2%); **448** sinalizadas como `hora_repetida` (mantidas); **4** descartadas (duplicata no CSV bruto) | 1.710.798 | decisão 1 (H01) |
| `forecast_weather.csv` → `previsao` | 3.424.512 | radiação, neve e precipitação previstas truncadas em zero; hora repetida do outono mantida e sinalizada | **61.559** valores de `direct_solar_radiation`, **41.682** de `surface_solar_radiation_downwards`, **36.466** de `snowfall` e **79.808** de `total_precipitation` truncados; **896** linhas sinalizadas como `hora_repetida` (448 chaves; mantidas) | 3.424.512 | decisões 2 (H13) e 15; H27 |
| `historico` → `historico_condado` | — | média por condado e hora (e `ocorrencia`) | — | 244.400 (16 condados × 15.275) | decisão 7 (H03) |
| `previsao` → `previsao_condado` | — | média por condado, rodada e hora-alvo | — | 489.216 | decisão 7 (H03) |
| calendário | — | feriados `holidays` EE | 21 feriados, 21 vésperas, em 637 dias | 637 | decisão 9 (H11) |
| neve | — | neve acumulada por condado e dia | 49,4% dos condado-dias de nov–mar com ≥ 1 cm | 10.192 | decisão 10 (H04) |

### Trocas de horário (as linhas "cerca de 448")

A decisão 1 conta 1 h × 112 pontos × 4 trocas = 448 posições, metade duplicadas no outono e metade vazias na
primavera. A conta deste PR, por tabela:

| Troca | Histórico | Previsão | Alvo | Preços |
|---|---|---|---|---|
| Outono (31/10/2021 e 30/10/2022) | **448 linhas** na hora repetida (2 cópias × 112 estações × 2 outonos, em 224 pares) | **896 linhas** (448 chaves × 2 cópias) | `target` nulo às 03:00 (126 + 136) | 2 linhas `hora_troca` |
| Primavera (27/03/2022 e 26/03/2023) | **224 linhas inexistentes** (a 03:00 local não existe: 2 × 112) | 03:00 ausente | `target` nulo às 03:00 (134 + 132) | 2 horas ausentes (02h CET) |
| Total | 448 linhas repetidas + 224 vazias = 672 posições | — | **528** descartadas | — |

- **Hora repetida do outono: mantida, não descartada.** Os rótulos 03:00 e 04:00 (UTC+3) do histórico são instantes
  distintos (00:00 e 01:00 UTC), e `hours_ahead` 25 e 26 da previsão também. A decisão 1 escolheu a regra B justamente
  porque "não descarta nenhum registro". As duas cópias ficam com `hora_repetida` = True e `ocorrencia` 1 e 2
  (1 é a primeira vez que o relógio marca 03:00). A chave única do histórico é (estação, `datetime`, `ocorrencia`);
  a da previsão, (estação, `origin_datetime`, `hours_ahead`).
- **Como juntar ao alvo por hora local:** use só `hora_repetida` = False. O alvo dessa hora é nulo e foi descartado
  (decisão 3), então nenhuma linha de treino fica sem par. Nas tabelas por condado vale o mesmo: `historico_condado`
  e `previsao_condado` têm a coluna `hora_repetida`, e sem ela a junção por condado e hora duplicaria linhas. **Atenção nos lags do PR-04:**
  o filtro vale para junções na mesma hora; nos lags de 48 h e 168 h, a hora repetida deixa 264 linhas do alvo sem par (com o filtro) ou
  duplicadas (sem ele), então o PR-04 precisa tratar a hora repetida do lag explicitamente (o histórico por condado
  tem `ocorrencia` na chave; a previsão por condado se distingue por `hours_ahead`).
- **Primavera:** nada a descartar; as horas ausentes na tabela tratada são as duas 03:00 locais (`contagens.json`).
- **Neve:** nos dias de troca, `horas_previsao` registra as horas que entraram (23 na primavera, 25 no outono: 32 condado-dias
  em cada caso, os demais com 24). A neve observada soma as duas ocorrências da hora repetida.

### Outros achados nos dados (sem decisão de portão; tratados do jeito mais conservador)

- **4 linhas duplicadas no CSV bruto do histórico** (2022-11-12 15:00, estações 57,6/23,2 e 57,6/24,2, `data_block_id` 439),
  com valores diferentes (radiação de 526 contra 0 na mesma estação e hora). É a única exceção ao "não descartar":
  não é troca de horário e não há critério para escolher uma das cópias. Descartadas por inteiro e contadas à parte.
- **2 valores nulos** de `surface_solar_radiation_downwards` na previsão (2022-08-11, estação 59,7/23,7). Mantidos nulos;
  a imputação, se houver, é decisão do PR de atributos.
- **Relógio da rodada da previsão.** `origin_datetime` aparece às 01:00 (1.580.544 linhas, de nov a mar) e às 02:00
  (1.843.968, de abr a out). Por isso o dia D cai em `hours_ahead` **22–45 no verão e 23–46 no horário padrão**
  (CLAUDE.md diz 22–45). Medido nos 637 dias (rodada de D-1, um condado): a regra fixa 22–45 só está certa em 341 dias.
  Nos outros 296 ela erra: nos 292 dias de horário padrão traz a hora 22 (que é D-1 23:00) e perde a 46 (D 23:00); nos 2 dias de
  primavera só traz a hora 22 de D-1; nos 2 de outono só perde a 46. Por estação são 294 linhas a mais e 294 a menos (294 × 112 = 32.928
  linhas de cada tipo na tabela por estação). A seleção da rodada usa a data de `forecast_datetime`, que bate 100% com o `data_block_id`.
  Uma medição anterior deste PR deu 294 dias e a verificação independente, 292; a medição direta sobre as 637 rodadas deu 292 dias de horário padrão (mais 2 da primavera e 2 do outono) e é o número válido.

## Decisões aplicadas

- **Histórico em hora local (decisão 1, H01).** O rótulo é tratado como UTC+3 fixo (`Etc/GMT-3`) e convertido para
  `Europe/Tallinn`: no horário padrão (UTC+2) subtrai-se 1 h, no verão não muda. A conversão está em `dados/fuso.py`. O impacto no erro do modelo será medido
  no PR-04 (decisão 1, ressalvas). A causa (fuso fixo) é inferida, não confirmada.
- **Radiação prevista truncada em zero (decisão 2, H13).** Só a previsão tem negativos (máximo de 0,8 Wh/m² em módulo). O
  histórico não tem nenhum.
- **Neve e precipitação previstas truncadas em zero (decisão 15, achado do QA).** `snowfall` (mínimo −3,8e-6 m) e `total_precipitation`
  (mínimo −1,5e-5 m) têm o mesmo tipo de ruído numérico da radiação. Truncar antes da média por condado muda o valor contínuo da neve
  acumulada em 2.815 de 10.192 condado-dias, no máximo 0,0023 cm, e **não muda `com_neve` em nenhum**. A H04 foi medida sem a truncagem;
  o PR-04 deve rodar o modelo de inverno com e sem ela. Justificativa completa e opções em `hipoteses/decisoes.md` (decisão 15).
- **Preços em hora local (decisão 3, H02/H27).** O alinhamento reaproveita `src/enefit/tratamento_precos.py` (PR anterior),
  com a mesma guarda de premissa. As colunas originais ficam; a seleção por disponibilidade usa as originais.
- **Mapeamento estação → condado (decisão 7, H03).** Latitude e longitude arredondadas a 0,1° nos dois lados antes da junção
  (o arquivo traz 58,49999; sem arredondar só 13 das 49 estações mapeadas casam com as coordenadas do histórico, e arredondando casam as 49). 49 de 112 estações têm condado; 63 não
  entram na média de nenhum condado (1.926.288 linhas da previsão e 962.323 do histórico sem condado). O **condado 12**
  não tem estação: recebe a média nacional das 112 estações, marcada em `media_nacional`. A fonte dessa regra é o desenho da H03
  (`hipoteses/resultados/H03-cobertura-espacial-clima.md`, linhas 9 e 23: o condado 12 recebe a média nacional em todas as versões)
  e a H04 (`H04-neve-paineis.md`, linha 52: usa a média nacional de temperatura e de neve observada). A frase "sem média nacional" da decisão 7 recusa a média nacional como atributo **adicional** de todos os condados
  (versão C da H03, +2,24%, abaixo do limite); não proíbe o preenchimento do 12, que não tem outro clima.
- **Capacidade e radiação (decisões 4 e 5).** Nada a tratar aqui: `installed_capacity` e `eic_count` seguem em `cliente`
  (foto de D-2) e a radiação prevista segue em `previsao`; os atributos saem no PR-04.
- **Feriados (decisão 9, H11).** Biblioteca `holidays`, país EE, **versão 0.111**, gravada na coluna `versao_holidays` e
  fixada em `requirements.txt`. Colunas: `feriado`, `nome_feriado`, `vespera_feriado`, `dia_semana`, `fim_de_semana`.
- **Neve (decisão 10, H04).** Definição idêntica à da H04: neve observada (cm) desde o dia seguinte ao último dia com
  máxima acima de 0 °C nos 7 dias anteriores, até D-1 10h, mais a neve prevista de D (m de água equivalente × 1.000, razão
  10:1, suposição da H04); `com_neve` = acumulada ≥ 1,0 cm. A diferença para o script da H04 é que os dias com menos de 24
  horas previstas somam o que existe, em vez de ficarem sem neve prevista, e o corte do observado segue o rótulo (ver
  abaixo), ou seja, 09h local no inverno (o script da H04 usava 10h local). Conferência: 49,4% dos condado-dias de nov–mar
  têm neve (a H04 registra 49%).

## Junções

Toda junção por chave passa por `clima.juntar` (muitos-para-um, falha se a chave da direita repetir ou se o número de linhas mudar).
O pipeline tem duas: estação → condado, para o histórico e para a previsão. Testes: `test_juntar_falha_quando_a_chave_da_direita_repete`,
`test_anexar_condado_nao_muda_o_numero_de_linhas` e `test_juncao_estacao_condado_nao_muda_linhas` (dados reais). Há também testes de
chave única em todas as tabelas gravadas, com dados sintéticos e reais.

## O que está disponível às 11h de D-1 (`dados.disponibilidade.disponivel_para`)

`disponivel_para(D, bases)` recorta as tabelas tratadas à tabela de disponibilidade do `CLAUDE.md`:

| Base | Regra da função |
|---|---|
| `alvo` | `datetime` < D-1 00:00 (até 23:00 de D-2) |
| `cliente` | `date` ≤ D-2 |
| `precos`, `gas` | `forecast_date` < D (até D-1) e `origin_date` < D-1 (publicados em D-2); pelas colunas originais, nunca por `datetime_local` |
| `historico` | **rótulo** (`datetime_rotulo`, UTC+3) ≤ D-1 10:00, que é o mesmo que `data_block_id` ≤ o bloco de D; em hora local, ≤ D-1 **09:00 no horário padrão** e ≤ D-1 10:00 no verão |
| `previsao` | só a rodada de D-1 (`origin_datetime` no dia anterior) e só as linhas cujo `forecast_datetime` cai em D |
| `calendario`, `neve` | até D (cada linha de neve já respeita o próprio corte) |

**Histórico: a disponibilidade segue o `data_block_id`.** No arquivo, todo rótulo entre D-2 11h e D-1 10h chega no bloco de D
(conferido nas 1.710.802 linhas: `data_block_id` = bloco calculado pelo rótulo, ver `tests/test_dados_integracao.py`).
Como hora local = rótulo − 1 h no horário padrão, cortar a hora local em D-1 10h deixaria entrar o rótulo D-1 11h, que só chega
no bloco de D+1 (era o erro da primeira versão deste PR, apontado na verificação: 112 linhas a mais em 294 dos 637 dias,
e o mesmo corte alimentava a neve). Se o portão preferir a hora física local, a tabela do `CLAUDE.md` precisa dizer isso.

Leitura que merece conferência: para preços e gás, "D-1" foi lido como "preço do dia D-1, publicado em D-2". O preço do dia D
sai por volta das 13h CET de D-1, depois do corte das 11h. Se a tabela do `CLAUDE.md` quis dizer outra coisa, é uma linha
em `disponivel_para`.

**Provas** (`tests/test_dados_disponibilidade.py`, `tests/test_dados_integracao.py`, `tests/test_dados_calendario_neve.py`):

1. Fronteira: a última linha aceita e a primeira recusada de cada base.
2. Invariância: trocar por valores absurdos (1e9) tudo que vem depois do corte deixa a saída idêntica, base a base (8 bases),
   em dois dias: 10/06/2022 e 15/01/2022 (inverno, quando hora local ≠ rótulo). Um teste de controle confere que o lixo existe nas
   bases estragadas e que a saída nunca o contém. Apagar o futuro (alvo, histórico, preços e previsão) também não muda a saída (10/06/2022).
   Em 9 dias consecutivos de junho confere-se só o limite máximo de cada base (item 1 estendido), não a invariância.
3. Histórico contra a definição real, não contra a da própria função: em 7 dias (inverno, verão e as duas trocas), todas as
   linhas devolvidas têm rótulo ≤ D-1 10h e nenhuma linha com rótulo ≤ D-1 10h falta.
4. Dados reais, 7 dias: o conjunto devolvido do histórico é exatamente o dos blocos `data_block_id` ≤ o de D.
5. Os testes detectam o vazamento: `test_os_testes_detectam_o_vazamento_de_uma_hora_no_inverno` aplica o mesmo critério a uma
   versão que corta a hora local em D-1 10h (o erro da primeira versão) e a reprova; `test_os_testes_detectam_preco_de_d_entrando`
   faz o mesmo para preços. Trocando a regra do histórico por esse corte, 14 testes falham.
6. Neve: observação com rótulo depois de D-1 10h (hora local 10h no inverno) não entra
   (`test_no_inverno_a_hora_local_das_10h_de_d1_ainda_nao_estava_disponivel`).

## Testes que rodam sem os dados

`tests/test_dados_pipeline_sintetico.py` roda o pipeline inteiro sobre CSVs sintéticos pequenos (com o outono de 2022) e confere
nulos descartados, hora repetida mantida, chaves únicas, junção sem duplicar linhas, condados sem estação e a função de
disponibilidade sobre a saída gravada. Funciona em qualquer clone e em CI. `tests/test_dados_integracao.py` confere as
contagens reais e só roda com `data/processado/` presente (o `skip` informa o motivo); rode o pipeline antes de rodar os testes.
Esses testes leem os Parquet gravados, e por isso `test_a_saida_gravada_e_do_codigo_atual` **falha** se o `sha256` do código em
`contagens.json` não for o do código atual (uma saída velha não passa em silêncio).

## Registro do teste vermelho do QA: como e por que foi tratado

1. O QA reproduziu a especificação (neve acumulada não negativa) e achou 180 condado-dias com valor entre −0,0019 e 0 cm. O código
   estava errado, não o teste. O teste `test_neve_acumulada_nao_e_negativa` foi **mantido vermelho** e commitado assim, em vez de ser
   marcado como falha esperada ou ter uma tolerância arbitrária, para que o achado ficasse visível na suíte até haver decisão.
2. Foram pesadas três opções (truncar no tratamento, só documentar, truncar só na neve), com a evidência medida. O portão escolheu
   truncar no tratamento da previsão, no padrão da radiação (decisão 15).
3. A correção está em `tratar_previsao` (`COLUNAS_TRUNCADAS_EM_ZERO`). O teste do QA ficou **verde sem ser alterado**.
4. A justificativa virou teste: `test_truncar_a_neve_prevista_nao_muda_com_neve_e_o_desvio_e_minimo` recalcula, a partir do CSV bruto,
   a neve com e sem a truncagem e exige os 180 negativos antes, zero depois, nenhum `com_neve` diferente e desvio máximo abaixo de
   0,003 cm. Ele refaz a truncagem por conta própria (não chama `tratar_previsao`): **prova o efeito da decisão nos dados reais, não que o
   código a aplica**. Se os dados mudarem, ele falha e a decisão precisa ser revista.
5. Quem garante que o código aplica a truncagem, e antes da média por condado, são os testes unitários
   `test_previsao_trunca_neve_e_precipitacao_negativas_em_zero_e_nao_mexe_nos_positivos` e
   `test_media_por_condado_da_neve_prevista_so_fica_correta_se_a_truncagem_vem_antes_da_media`, mais o `test_neve_acumulada_nao_e_negativa`
   do QA (sobre a saída gravada) e o teste do `sha256` (saída gravada por outro código). A verificação confirmou por mutação que o teste
   de evidência sozinho não pega a remoção da truncagem e que os dois unitários pegam. O `test_neve_acumulada_nao_e_negativa` só pega depois
   de o pipeline rodar de novo (e o teste do `sha256` falha antes disso); essa combinação não foi medida por mutação.

## Pendências para o portão

O PR segue três leituras que a tabela de disponibilidade do `CLAUDE.md` não diz com estas palavras. Nenhuma foi escrita no
`CLAUDE.md` (é o documento de regras do projeto; a mudança é do portão):

1. **Histórico pelo `data_block_id` (decidido na revisão deste PR).** O corte é o rótulo de D-1 10h, que é 09h local no inverno. Texto
   sugerido para a linha do histórico: "tempo medido: rótulo (UTC+3) até D-1 10h, o que equivale ao `data_block_id` do dia D; em hora
   local, até 09h no horário padrão e até 10h no verão".
2. **`hours_ahead` do dia D.** Texto sugerido para a linha da previsão: "o dia D cai em `hours_ahead` 22–45 no verão e 23–46 no horário
   padrão; selecione pela data de `forecast_datetime`".
3. **Preços e gás: "D-1" = preço do dia D-1, publicado em D-2.** Não foi conferido contra a publicação real do mercado.

Interpretações de decisões que também pedem confirmação do portão (apontadas na verificação):

4. **Condado 12 com média nacional:** a decisão 7 diz "sem média nacional"; este PR a lê como recusa da média nacional como atributo
   adicional (versão C da H03), e mantém o preenchimento do condado 12, que vem do desenho da H03 e da H04.
5. **Truncagem em zero de `snowfall` e `total_precipitation` previstos (decisão 15):** por analogia com a H13; a H04 foi medida sem ela.

Limites conhecidos (sem ação neste PR): o `sha256` do código cobre só `src/dados/*.py`, não os dados de entrada nem as versões das
bibliotecas; e a faixa 22–45 de `hours_ahead` do `CLAUDE.md` segue sem alteração.

## Fora do escopo

Lags de 48 h e 168 h, graus-dia (PR-04), validação temporal (PR-03), painel.
