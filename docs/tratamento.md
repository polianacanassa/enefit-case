# Tratamento das bases (PR-02)

Código: `src/dados/`. Testes: `tests/test_dados_*.py`. Decisões de origem: [`hipoteses/decisoes.md`](../hipoteses/decisoes.md).

```bash
pip install -r requirements.txt
PYTHONPATH=src python -m dados.pipeline --entrada data/extraido --saida data/processado   # ~20 s
python -m pytest
```

A saída vai para `data/processado/` (Parquet, fora do Git, como `data/extraido/`). O pipeline também grava
`data/processado/contagens.json` com todos os números abaixo. Os testes de integração (`tests/test_dados_integracao.py`)
conferem esses números e só rodam se a pasta existir.

## Contagens por base

| Base | Linhas lidas | Tratamento | Linhas afetadas | Linhas gravadas | Decisão |
|---|---|---|---|---|---|
| `train.csv` → `alvo` | 2.018.352 | descarta `target` nulo | **528** descartadas (126 em 31/10/2021, 134 em 27/03/2022, 136 em 30/10/2022, 132 em 26/03/2023; todas às 03:00) | 2.017.824 | decisão 3 (H02) |
| `client.csv` → `cliente` | 41.919 | só confere chave única | 0 | 41.919 | — |
| `gas_prices.csv` → `gas` | 637 | só confere chave única e `origin_date` = `forecast_date` − 1 dia | 0 | 637 | — |
| `electricity_prices.csv` → `precos` | 15.286 | soma 1 h ao `forecast_date` e ao `origin_date` (colunas `datetime_local` e `origin_local`), o ano todo | **15.286** deslocadas; 2 horas ausentes na primavera (02h CET de 27/03/2022 e 26/03/2023); 2 linhas `hora_troca` no outono | 15.286 | decisão 3 (H02) e H27 |
| `historical_weather.csv` → `historico` | 1.710.802 | rótulo UTC+3 fixo convertido para Europe/Tallinn; `datetime_rotulo` guarda o original | **790.274** deslocadas (46,2%); **448** descartadas (hora repetida do outono); **4** descartadas (duplicata no CSV bruto) | 1.710.350 | decisão 1 (H01) |
| `forecast_weather.csv` → `previsao` | 3.424.512 | radiação prevista truncada em zero; descarta a hora repetida do outono | **61.559** valores de `direct_solar_radiation` e **41.682** de `surface_solar_radiation_downwards` truncados; **896** linhas descartadas (448 chaves) | 3.423.616 | decisão 2 (H13); H27 |
| `historico` → `historico_condado` | — | média por condado e hora | — | 244.336 (16 condados × 15.271 horas) | decisão 7 (H03) |
| `previsao` → `previsao_condado` | — | média por condado, rodada e hora-alvo | — | 489.088 | decisão 7 (H03) |
| calendário | — | feriados `holidays` EE | 21 feriados, 21 vésperas, em 637 dias | 637 | decisão 9 (H11) |
| neve | — | neve acumulada por condado e dia | 49,1% dos condado-dias de nov–mar com ≥ 1 cm | 10.192 | decisão 10 (H04) |

### Trocas de horário (as linhas "cerca de 448")

- **Histórico, outono (31/10/2021 e 30/10/2022):** os rótulos 03:00 e 04:00 (UTC+3) viram a mesma 03:00 local. São
  2 linhas × 112 estações × 2 outonos = **448** linhas, todas descartadas (não há como saber qual das duas é "a" 03:00).
  É o número da decisão 1 (1 h × 112 pontos × 4 trocas, contando só as duplicadas).
- **Histórico, primavera (27/03/2022 e 26/03/2023):** a 03:00 local não existe. Ficam **224** linhas que não existem
  (2 × 112), então não há o que descartar; as horas ausentes na tabela tratada são as 4 das 03:00 das trocas.
- **Previsão, outono:** dentro de uma rodada, a 03:00 aparece duas vezes (`hours_ahead` 25 e 26 em 31/10/2021 e 30/10/2022, e
  `hours_ahead` 1 e 2 nas rodadas do próprio dia de troca). 448 chaves com 2 linhas cada = **896** linhas descartadas.
  Na primavera a previsão não tem 03:00 (nada a descartar).
- **Alvo:** o `target` nulo às 03:00 dos 4 dias (**528** linhas) é descartado; o alvo tem sempre 24 timestamps por dia.
- **Preços:** 2 horas ausentes na primavera e 2 linhas `hora_troca` no outono (`tratamento_precos`, PR de preços).

Descartar a hora repetida por inteiro é a leitura de "tratada como a própria troca" (decisões 1 e 3): o alvo dessa hora é
nulo e some, então nenhuma linha de treino perde par. O efeito: os 4 dias de troca ficam com 23 horas previstas, e a
radiação e a neve prevista desses 4 dias somam só as horas que existem (campo `horas_previsao` na tabela de neve: 64
condado-dias com 23 horas, os demais com 24).

### Outros achados nos dados (sem decisão de portão; tratados do jeito mais conservador)

- **4 linhas duplicadas no CSV bruto do histórico** (2022-11-12 15:00, estações 57,6/23,2 e 57,6/24,2, `data_block_id` 439),
  com valores diferentes (radiação de 526 contra 0 na mesma estação e hora). Descartadas por inteiro porque não há
  critério para escolher. Ficam fora dos 448.
- **2 valores nulos** de `surface_solar_radiation_downwards` na previsão (2022-08-11, estação 59,7/23,7). Mantidos nulos;
  a imputação, se houver, é decisão do PR de atributos.
- `origin_datetime` da previsão aparece às 01:00 (1.580.544 linhas) e às 02:00 (1.843.968). A seleção da rodada usa só a
  data de `origin_datetime`, então a regra do corte vale nos dois casos.

## Decisões aplicadas

- **Histórico em hora local (decisão 1, H01).** O rótulo é tratado como UTC+3 fixo (`Etc/GMT-3`) e convertido para
  `Europe/Tallinn`: no horário padrão (UTC+2) subtrai-se 1 h, no verão não muda. O impacto no erro do modelo será medido
  no PR-04 (decisão 1, ressalvas). A causa (fuso fixo) é inferida, não confirmada.
- **Radiação prevista truncada em zero (decisão 2, H13).** Só a previsão tem negativos (máximo de 0,8 Wh/m² em módulo). O
  histórico não tem nenhum.
- **Preços em hora local (decisão 3, H02/H27).** O alinhamento reaproveita `src/enefit/tratamento_precos.py` (PR anterior),
  com a mesma guarda de premissa. As colunas originais ficam; a seleção por disponibilidade usa as originais.
- **Mapeamento estação → condado (decisão 7, H03).** Latitude e longitude arredondadas a 0,1° nos dois lados antes da junção
  (o arquivo traz 58,49999; sem arredondar só 42 das 49 estações mapeadas casam). 49 de 112 estações têm condado; 63 não
  entram na média de nenhum condado (1.925.784 linhas da previsão e 962.071 do histórico sem condado). O **condado 12**
  não tem estação: recebe a média nacional das 112 estações, marcada em `media_nacional`.
- **Capacidade e radiação (decisões 4 e 5).** Nada a tratar aqui: `installed_capacity` e `eic_count` seguem em `cliente`
  (foto de D-2) e a radiação prevista segue em `previsao`; os atributos saem no PR-04.
- **Feriados (decisão 9, H11).** Biblioteca `holidays`, país EE, **versão 0.111**, gravada na coluna `versao_holidays` e
  fixada em `requirements.txt`. Colunas: `feriado`, `nome_feriado`, `vespera_feriado`, `dia_semana`, `fim_de_semana`.
- **Neve (decisão 10, H04).** Definição idêntica à da H04: neve observada (cm) desde o dia seguinte ao último dia com
  máxima acima de 0 °C nos 7 dias anteriores, até D-1 10h, mais a neve prevista de D (m de água equivalente × 1.000, razão
  10:1, suposição da H04); `com_neve` = acumulada ≥ 1,0 cm. A diferença para o script da H04 é que os dias com menos de 24
  horas previstas somam o que existe, em vez de ficarem sem neve prevista. Conferência: 49,1% dos condado-dias de nov–mar
  têm neve (a H04 registra 49%).

## Junções

Toda junção passa por `clima.juntar` (muitos-para-um, falha se a chave da direita repetir ou se o número de linhas mudar).
O pipeline tem duas: estação → condado, para o histórico e para a previsão. Testes: `test_juntar_falha_quando_a_chave_da_direita_repete`,
`test_anexar_condado_nao_muda_o_numero_de_linhas` e `test_juncao_estacao_condado_nao_muda_linhas` (dados reais). Há também testes de
chave única em todas as tabelas gravadas.

## O que está disponível às 11h de D-1 (`dados.disponibilidade.disponivel_para`)

`disponivel_para(D, bases)` recorta as tabelas tratadas à tabela de disponibilidade do `CLAUDE.md`:

| Base | Regra da função |
|---|---|
| `alvo` | `datetime` < D-1 00:00 (até 23:00 de D-2) |
| `cliente` | `date` ≤ D-2 |
| `precos`, `gas` | `forecast_date` < D (até D-1) e `origin_date` < D-1 (publicados em D-2); pelas colunas originais, nunca por `datetime_local` |
| `historico` | hora local ≤ D-1 10:00 (a janela mais recente é D-2 11h a D-1 10h; o que veio antes já havia chegado) |
| `previsao` | só a rodada de D-1 (`origin_datetime` no dia anterior) e só as linhas cujo `forecast_datetime` cai em D |
| `calendario`, `neve` | até D (cada linha de neve já respeita o próprio corte) |

Leitura que merece conferência: para preços e gás, "D-1" foi lido como "preço do dia D-1, publicado em D-2". O preço do dia D
sai por volta das 13h CET de D-1, depois do corte das 11h. Se a tabela do `CLAUDE.md` quis dizer outra coisa, é uma linha
em `disponivel_para`.

**Prova de que nada posterior ao corte é usado** (`tests/test_dados_disponibilidade.py`): (1) fronteira, a última linha
aceita e a primeira recusada de cada base; (2) invariância, trocar por valores absurdos (1e9) tudo que vem depois do corte,
ou apagar essas linhas, deixa a saída idêntica, para cada base; (3) o mesmo vale para 9 dias consecutivos e para os dias de
troca de horário; (4) com os dados reais, em 5 dias (inclusive as 4 trocas e o último dia). Dois testes de mutação foram feitos à mão
(histórico vazando 1 h; preços de D entrando): 12 e 14 testes falharam.

## Fora do escopo

Lags de 48 h e 168 h, graus-dia (PR-04), validação temporal (PR-03), painel.
