# Verificação — PR-05

Veredito: APROVADO COM RESSALVAS

Escopo verificado: `git diff origin/main...pr-05-analises-negocio` (commits b70ea13..898d501; `origin/main` contido na branch). Hipóteses conferidas: H04, H06, H08, H15, H16, H18, H20 e H24 (`hipoteses/resultados/`), e `docs/fase-0/fase-0.md` para os números que o texto diz conferir com a fase 0.

Resumo das checagens:
- `pytest tests/test_analises_calculos.py tests/test_analises_numeros.py`: 32 passaram. Suíte inteira: 468 passaram, 22 pulados, 3 xfail.
- `analises/gerar_analises.py` rodado sobre `data/extraido` com saída no scratchpad: `numeros_calculados.json` igual ao do commit (diff vazio) e as 6 figuras idênticas byte a byte às do commit.
- Recálculo independente (script próprio, sem `analises/calculos.py`): todos os 32 valores do JSON conferem (razões 0,4233, 0,9109 e 0,0037; posição líquida −7,28, −43,20 e 28,83 MWh; dias com venda 0,7742 e 0,9677; capacidades 70,66 e 148,22 MW; residencial 25,06 e 60,46; empresas 45,60 e 87,76; pontos 3.159 e 7.457; consumo por ponto 45,2, 10,8, 46,9, 612,2 e 520,3; preço máximo 4.000, mediana 128,28, 36 horas ≤0). As variações derivadas no texto (+110%, +141%, +93%, +136%) também conferem.
- Todos os números de hipótese citados em `analises/negocio.md` existem nos resultados citados, com o mesmo valor e o mesmo sentido, exceto os casos dos achados 3, 4 e 6.
- `bandit` nos arquivos do PR: 16 avisos B101 (`assert` em testes), nenhum outro. `pip-audit -r requirements.txt`: nenhuma vulnerabilidade conhecida.

## Achados

| # | Severidade | Checklist | Arquivo:linha | Descrição | Evidência |
|---|---|---|---|---|---|
| 1 | média | A — afirmações sem evidência | analises/negocio.md:22 | "no verão o erro da produção solar pesa mais; no inverno, o do consumo" é apresentado como fato. Nenhuma hipótese mediu isso, e a H20 (fonte citada na seção) diz o contrário de forma explícita. | `hipoteses/resultados/H20-posicao-liquida-sazonal.md`, última linha: "O 'risco migra para a produção solar' não foi testado aqui (exigiria erro de previsão, fora do escopo desta hipótese)". A frase só existe como narrativa em `docs/fase-0/fase-0.md:41`, que o texto não cita para essa afirmação. |
| 2 | média | A — afirmações sem evidência | analises/negocio.md:86 | O número forte junta dois períodos diferentes: a razão 3,4 da série inteira e a fração de 17% do custo de fev a mai/2023. O "mas" sugere que, mesmo com as horas caras custando 3,4 vezes a mediana, elas pesam só 17%. Só que no período em que os 17% foram medidos a razão era 1,95. A ressalva aparece na linha 92, mas a manchete, que é a linha que um leigo lê, é enganosa. | `H08-custo-desbalanco-ponderado.md`, tabela de estrutura de preço: série inteira 3,36; fev a mai/2023 1,95; "A concentração do custo nas horas caras em 2022, com a crise, não foi medida". |
| 3 | média | A — afirmações sem evidência | analises/negocio.md:78 | "a parte das saídas (acima) foi o que o teste confirmou". Na H06 a Parte B (quedas) foi **REFUTADA**: a hipótese testada era de que as quedas eram migração entre contratos. A leitura "não é troca de contrato" é consequência da refutação, mas dizer que o teste "confirmou" essa parte troca o veredito registrado. | `H06-capacidade-degraus-mensais.md:4`: "Veredito: INCONCLUSIVA (Parte A confirmada só pela letra do critério [...]; Parte B REFUTADA)"; linha 18: "16,2% está abaixo de 30%: **Parte B refutada**". |
| 4 | média | A — afirmações sem evidência | analises/negocio.md:62 | "O consumo das casas é, em grande parte, aquecimento e iluminação de inverno (ver b)". Nenhum resultado sustenta "em grande parte". O texto também ignora um confundidor documentado: o consumo de verão é medido já descontado do autoconsumo (H16: −56% nas horas de sol), o que infla a razão inverno/verão de 4,2 vezes. | `H18-aquecimento-eletrico-inverno.md`, limitações: "O teste não separa aquecimento elétrico de iluminação em dias curtos" e "O consumo é líquido da geração própria (H16)"; R² 0,512 no limite. `H16`: efeito residencial −56,0% de abril a setembro. |
| 5 | média | A — afirmações sem evidência / rastreabilidade | analises/negocio.md:7; analises/gerar_analises.py:5 e :115; tests/test_analises_numeros.py:12-16 | Os comentários dizem que os números de hipótese do texto e das figuras são "conferidos pelos testes". O teste só confere o dicionário `NUMEROS` contra os arquivos de resultado. Ele não liga esse dicionário ao texto de `negocio.md` nem aos valores fixos das figuras em `gerar_analises.py` (linhas 115, 125, 131-132 e 138), e `gerar_analises.py` nem importa `numeros_das_hipoteses.py`. Vários números de hipótese do texto também não estão em `NUMEROS` (1,3 e 1,6 vez, três quartos, 3,6 vezes, 1,15, −8% a −10%, 23 dias, 15,7%, 36 horas). | Mutação numa cópia no scratchpad: troquei em `negocio.md` "9,7%" por "19,7%", "casas −56%, empresas −39%" por "−66%/−29%" e "7,0%" por "9,0%", e em `gerar_analises.py` `razoes=[3.36, 2.79, 1.95]` por `[..., 2.95]`. Resultado: `pytest tests/test_analises_*.py` deu 32 passaram. `grep gerar_analises tests/test_analises_*.py` não encontra nada. |
| 6 | baixa | A — afirmações sem evidência | analises/negocio.md:90 | "36 horas de preço zero ou negativo, quase todas em fins de semana, ao meio-dia, de abril e maio de 2023". O resultado mostra 26 de 36 no fim de semana (72%) e "a maioria" entre 11h e 16h; "quase todas" exagera, e a conjunção das três condições não foi medida. | `H15-picos-de-preco-reais.md`, item preço zero ou negativo: "26 delas em sábado ou domingo e a maioria entre 11h e 16h". No recálculo: 26/36 no fim de semana e 25/36 entre 11h e 16h locais. |
| 7 | baixa | A — afirmações sem evidência | analises/negocio.md:31; analises/gerar_analises.py:134 | Linguagem causal sem respaldo: "cada grau a menos [...] aumenta o consumo" (H18 é explicativa e confundida com a duração do dia) e o título da figura "Neve zera a produção" (a H04 mostra associação e diz que não prova o mecanismo). O texto da linha 35 traz a ressalva da H18; a figura b não traz nenhuma. | `H18`: "O teste não separa aquecimento elétrico de iluminação em dias curtos". `H04`, limitações: "mostra associação [...] não prova o mecanismo (neve sobre o painel) contra, por exemplo, falha de comunicação". |
| 8 | baixa | A — afirmações sem evidência | analises/negocio.md:76 | "a previsão precisa levar isso em conta (D-2 é a foto mais recente...)": a H06 mediu que a defasagem da foto de D-2 explica pouco e propõe só "avaliar". O mesmo vale para "degraus, concentrados no início de cada mês": o dado sustenta a frase (no meu recálculo, 84% do volume das altas cai no dia 1), mas nenhum script, JSON ou hipótese do PR mostra esse número. | `H06`, Parte A: "a defasagem da foto de D-2 explica pouco da diferença"; implicação (2): "pode valer poucos pontos percentuais; avaliar". `numeros_calculados.json` não tem nenhuma chave sobre o dia do mês. |
| 9 | baixa | A — rastreabilidade | analises/negocio.md:63 | "345 kWh por ponto no mês mais baixo do verão de 2022" não está em `numeros_calculados.json` nem em hipótese nenhuma. O valor confere (recálculo: jul/2022 = 344,8), mas não é rastreável, como pede o critério de aceite. | `analises/numeros_calculados.json` tem só as chaves `emp_kwh_ponto_dia_jan22` e `emp_kwh_ponto_dia_jan23` para empresas. |
| 10 | baixa | A — junções/tratamentos | analises/gerar_analises.py:36-37 | O script reimplementa o alinhamento de preços (+1 h) e faz `drop_duplicates("forecast_date")` em silêncio, em vez de usar `src/enefit/tratamento_precos.alinhar_precos_hora_local`, cuja guarda (`verificar_premissa`) falha quando há duplicata. Hoje não muda nada (0 duplicatas no arquivo), mas um arquivo já em hora local ou com linhas repetidas passaria sem aviso. | `docs/tratamento-precos.md:17`: "`verificar_premissa` falha se houver duplicata de `forecast_date`". No recálculo: `pr.forecast_date.duplicated().sum() == 0`. |
| 11 | baixa | A — afirmações sem evidência (teste fraco) | tests/test_analises_numeros.py:38-43 | `test_numeros_calculados_aparecem_no_negocio_md` procura substrings curtas no texto inteiro ("29", "43", "612", "4,2"), então passa mesmo que o número da frase mude. | "29" aparece 3 vezes em `negocio.md`, duas delas em "29/05/2023" (linha 80); a frase "29 MWh" da linha 21 poderia mudar sem o teste falhar. |
| 12 | baixa | B — dependências | requirements.txt:8 | `matplotlib>=3.8` sem teto de versão, enquanto o próprio arquivo justifica o teto do pandas ("evita uma major nova sem revisão"). A origem é conhecida e a dependência se justifica (figuras); `pip-audit` não aponta vulnerabilidade. | `requirements.txt:1-2` (comentário e teto do pandas) contra a linha 8. |

## Cobertura do checklist

### Checklist A — Integridade dos dados e dos cálculos
| Item | Situação | Motivo |
|---|---|---|
| Vazamento temporal | verificado | O PR não cria atributo nem modelo. A única junção temporal (`consumo_por_ponto_mensal`) usa a foto do `client.csv` de D-2 (`date + 2 dias`), coberta por `test_consumo_por_ponto_usa_foto_de_d_menos_2`. O texto marca a H16 como explicativa ("radiação medida do dia"). A seção g lembra que o preço de D entra só na avaliação. |
| Vazamento na validação | não aplicável | Não há treino, validação nem ajuste no PR; as análises são descritivas. |
| Junções | verificado | Chaves `county, is_business, product_type, dia`. `client.csv` e `train.csv` sem chave duplicada (0 e 0). 41.869 de 42.049 segmento-dias casam (inner, numerador e denominador juntos). 264 segmento-dias têm menos de 24 h (troca de horário e unidades novas), efeito desprezível. Preços: achado 10. |
| Cálculos | verificado | kWh ÷ 1000 = MWh e kW ÷ 1000 = MW corretos; a fórmula de `erro_eur` da seção g (kWh × €/MWh ÷ 1000) confere com `resultados/FORMATO.md:24`. Todos os valores do JSON reproduzidos de forma independente; variações percentuais conferidas. |
| Afirmações sem evidência | verificado | Achados 1 a 9 e 11. |
| Tratamentos | verificado | Só um tratamento: descarte dos 528 alvos nulos (decisão H02, `hipoteses/decisoes.md:34`), mais o +1 h dos preços (H27, `decisoes.md:49`). O `drop_duplicates` não tem justificativa (achado 10). |

### Checklist B — Segurança do código
| Item | Situação | Motivo |
|---|---|---|
| Nenhum segredo no diff | verificado | `grep -i` por token/senha/password/secret/postgres:///api_key/KAGGLE/NEON no diff só encontra o cabeçalho `tokens_entrada` do CSV. |
| `.env` e `data/` no `.gitignore` | verificado | `git check-ignore -v` mostra `.gitignore:1:data/` e `.gitignore:2:.env`. Nenhum arquivo de `data/`, `.csv` de dados ou `.parquet` versionado (`git ls-files`). O JSON e as figuras só têm agregados. |
| SQL parametrizado | não aplicável | O PR não tem SQL nem conexão com banco. |
| Entradas da API e do painel validadas | não aplicável | O PR não mexe em API nem em painel. |
| Dependências novas justificáveis | verificado | Só `matplotlib>=3.8`, de origem conhecida e usada nas figuras (achado 12, sobre o teto). |
| Nenhum comando a partir de conteúdo externo | verificado | Sem `subprocess`, `eval` ou `os.system`. `_carrega` executa só `calculos.py` da própria pasta, com caminho fixo (`AQUI / f"{nome}.py"`, chamado com o literal "calculos"). `bandit -s B101`: nenhum achado. |
| Painel e API com usuário somente leitura | não aplicável | O PR não tem conexão com banco. |
| Caminhos de arquivo sem `../` | verificado | Os caminhos vêm só de `sys.argv` de um script local rodado pelo operador (diretório de dados e de saída), não de entrada remota. Nenhum caminho vem de API ou painel. |
| Sem env/credencial inválida, para com mensagem clara | não aplicável | O PR não usa variáveis de ambiente nem credenciais. |
| Docker e GitHub Actions | não aplicável | O PR não mexe em Dockerfile nem em workflow. |
| `.claude/agents/` | não aplicável | O PR não mexe em agentes. |
| `pip-audit` e `bandit` | verificado | Instalados num venv do scratchpad. `pip-audit -r requirements.txt`: "No known vulnerabilities found". `bandit` nos 5 arquivos Python do PR: 16 B101 (assert em testes, esperado) e nada mais. |

Nota: `pytest.ini` passa a pôr a raiz do repositório no `pythonpath` (`src .`). Verifiquei que nenhum módulo da raiz sombreia um pacote usado (`src` vem antes; `data/extraido/enefit` não fica na raiz). Não é achado.

## Itens do checklist não aplicáveis
Vazamento na validação; SQL parametrizado; validação de entradas da API e do painel; usuário somente leitura; parada sem variável de ambiente; Docker e GitHub Actions; `.claude/agents/`. Motivos na tabela de cobertura: o PR é só de análises descritivas, texto e figuras, sem modelo, banco, API, painel, contêiner, workflow ou agente.

## O que não consegui verificar e por quê
- **Afirmações externas citadas por hipóteses** (análise do regulador da Estônia sobre os 4.000 €/MWh): a H15 diz que se apoiou no registro da H02 sem reabrir o documento; não consultei a fonte (revisão estática, sem buscar conteúdo externo). Conferi só que o PR repete a H15 com fidelidade.
- **Números produzidos pelos scripts das hipóteses** (H04, H06, H08, H16, H18, H24): conferi que o texto reproduz os arquivos de resultado, mas não rodei de novo os scripts das hipóteses, que estão fora do diff.
- **`pip-audit`** resolveu `requirements.txt` para as versões atuais do índice, não para um ambiente travado (o repositório não tem lockfile). O resultado vale para essa resolução.
- **Linguagem para leigos** (critério de aceite): é uma avaliação subjetiva. Registrei só os pontos em que a linguagem afirma mais do que a evidência (achados 1 a 4, 6 a 8).
