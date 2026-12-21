"""Números das análises que vêm dos resultados das hipóteses (não recalculados aqui).

Cada entrada guarda: (1) o valor como aparece no arquivo de resultado, (2) o arquivo em `hipoteses/resultados/`,
(3) o que o número diz e (4) como ele aparece em `analises/negocio.md`. `tests/test_analises_numeros.py` confere
os dois lados: o valor existe no resultado citado e a forma do texto existe em `negocio.md`. As figuras
`b_efeito_do_tempo.png`, `c_consumo_liquido.png` e `f_preco.png` leem os valores daqui (`valor`), então um número
trocado aqui ou um resultado reescrito faz o teste falhar.
"""
import re

# nome: (texto no resultado, arquivo, o que o número diz, texto em negocio.md)
NUMEROS = {
    "h18_inclinacao_pct_por_grau": ("−4,14%", "H18-aquecimento-eletrico-inverno.md", "consumo residencial maior a cada grau a menos, em dias úteis de inverno", "é maior em 4,1% do consumo médio de inverno a cada grau a menos"),
    "h18_r2": ("0,512", "H18-aquecimento-eletrico-inverno.md", "R² da relação consumo e temperatura no inverno (limite do critério: 0,5)", "R² de 0,51"),
    "h24_faixa_menor_10": ("−7,02", "H24-consumo-temperatura-nao-linear.md", "inclinação abaixo de −10 °C, em % do consumo médio por °C", "um consumo 7,0% maior"),
    "h24_faixa_10_a_0": ("−4,65", "H24-consumo-temperatura-nao-linear.md", "inclinação de 0 a 10 °C", "4,7% entre 0 e 10 °C"),
    "h24_faixa_0_a_menos10": ("−5,65", "H24-consumo-temperatura-nao-linear.md", "inclinação de −10 a 0 °C", None),
    "h24_faixa_maior_10": ("−0,12", "H24-consumo-temperatura-nao-linear.md", "inclinação acima de 10 °C", None),
    "h24_diferenca_relativa": ("50,9%", "H24-consumo-temperatura-nao-linear.md", "diferença entre as inclinações das faixas extrema e de 0 a 10 °C", "uma diferença relativa de 51%"),
    "h04_zeros_com_neve": ("9,7%", "H04-neve-paineis.md", "dias com produção zero ao meio-dia, com neve acumulada", "9,7% dos dias tiveram produção zero ao meio-dia"),
    "h04_zeros_sem_neve": ("1,6%", "H04-neve-paineis.md", "dias com produção zero ao meio-dia, sem neve", "contra 1,6% sem neve"),
    "h04_razao": ("3,97", "H04-neve-paineis.md", "razão de proporções (mesma luz prevista) entre dias com e sem neve", "razão 3,97"),
    "h16_efeito_residencial": ("−56,0%", "H16-consumo-liquido-autoconsumo.md", "queda do consumo residencial por ponto em dias claros contra nublados, 10h–15h", "cai 56%"),
    "h16_efeito_empresas": ("−39,3%", "H16-consumo-liquido-autoconsumo.md", "queda do consumo das empresas, mesmo critério", "empresas −39%"),
    "h16_efeito_todas": ("−39,6%", "H16-consumo-liquido-autoconsumo.md", "queda geral, mesmo critério", None),
    "h20_dias_com_venda_mai23": ("96,8%", "H20-posicao-liquida-sazonal.md", "dias de maio/23 com venda em ao menos uma hora das 11h às 14h", "Em 97% dos dias de maio de 2023"),
    "h20_dias_com_compra_mai23": ("100%", "H20-posicao-liquida-sazonal.md", "dias de maio/23 com compra em todas as horas das 20h às 5h", "em 100% dos dias houve compra"),
    "h06_quedas": ("767", "H06-capacidade-degraus-mensais.md", "quedas diárias de capacidade nos contratos", "767 quedas diárias"),
    "h06_kw_quedas": ("28.024 kW", "H06-capacidade-degraus-mensais.md", "capacidade que saiu nessas quedas", "28.024 kW"),
    "h06_fracao_com_contrapartida": ("16,2%", "H06-capacidade-degraus-mensais.md", "parte do volume das quedas com alta equivalente no mesmo dia e condado", "Só 16,2% do volume das quedas"),
    "h06_kw_altas": ("104.435 kW", "H06-capacidade-degraus-mensais.md", "capacidade que entrou nas altas", "104.435 kW"),
    "h15_horas_acima_1000": ("Só 2 horas passam de 1.000", "H15-picos-de-preco-reais.md", "horas de preço acima de 1.000 €/MWh", "Só 2 horas passam de 1.000 €/MWh"),
    "h15_zero_ou_negativo_fim_de_semana": ("26 delas em sábado ou domingo", "H15-picos-de-preco-reais.md", "horas de preço zero ou negativo em fim de semana", "26 delas em fins de semana"),
    "h15_zero_ou_negativo_abr_mai": ("abril e maio de 2023 (33", "H15-picos-de-preco-reais.md", "horas de preço zero ou negativo em abril e maio de 2023", "33 em abril e maio de 2023"),
    "h08_razao_serie": ("3,36", "H08-custo-desbalanco-ponderado.md", "preço médio das 10% horas mais caras ÷ mediana, série inteira", "3,36 na série inteira"),
    "h08_razao_crise": ("2,79", "H08-custo-desbalanco-ponderado.md", "mesma razão, ago a nov/2022", "2,79 na crise"),
    "h08_razao_janelas": ("1,95", "H08-custo-desbalanco-ponderado.md", "mesma razão, fev a mai/2023 (janelas de teste)", "foi 1,95 nas janelas de teste"),
    "h08_fracao_custo_top10": ("17,2%", "H08-custo-desbalanco-ponderado.md", "parte do custo proxy nas 10% horas mais caras (por unidade, modelos A e B)", "15,7% a 17,2% do custo proxy"),
}


def valor(nome: str) -> float:
    """Valor numérico de uma entrada cujo texto no resultado tem um único número (vírgula decimal, sinal tipográfico, ponto de milhar).

    Levanta ValueError se o texto tiver mais de um número (por exemplo "abril e maio de 2023 (33"), em vez de devolver o primeiro.
    """
    t = NUMEROS[nome][0].replace("−", "-")
    achados = re.findall(r"-?\d[\d.]*(?:,\d+)?", t)
    if len(achados) != 1:
        raise ValueError(f"{nome}: o texto '{NUMEROS[nome][0]}' não tem exatamente um número")
    return float(achados[0].replace(".", "").replace(",", "."))
