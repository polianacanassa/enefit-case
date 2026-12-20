"""Números das análises que vêm dos resultados das hipóteses (não recalculados aqui).

Cada entrada guarda o valor como aparece no arquivo de resultado, o arquivo e uma descrição para leigos. O teste
`tests/test_analises_numeros.py` confere que o texto de cada valor existe no arquivo citado, então um número
trocado ou um resultado reescrito faz o teste falhar.
"""

# nome: (texto como aparece no resultado, arquivo em hipoteses/resultados/, o que o número diz)
NUMEROS = {
    "h18_inclinacao_pct_por_grau": ("−4,14%", "H18-aquecimento-eletrico-inverno.md", "consumo residencial sobe cerca de 4% a cada grau a menos, em dias úteis de inverno"),
    "h18_r2": ("0,512", "H18-aquecimento-eletrico-inverno.md", "R² da relação consumo e temperatura no inverno (limite do critério: 0,5)"),
    "h24_faixa_menor_10": ("−7,02", "H24-consumo-temperatura-nao-linear.md", "inclinação abaixo de −10 °C, em % do consumo médio por °C"),
    "h24_faixa_10_a_0": ("−4,65", "H24-consumo-temperatura-nao-linear.md", "inclinação de 0 a 10 °C"),
    "h24_faixa_0_a_menos10": ("−5,65", "H24-consumo-temperatura-nao-linear.md", "inclinação de −10 a 0 °C"),
    "h24_faixa_maior_10": ("−0,12", "H24-consumo-temperatura-nao-linear.md", "inclinação acima de 10 °C"),
    "h24_diferenca_relativa": ("50,9%", "H24-consumo-temperatura-nao-linear.md", "diferença entre as inclinações das faixas extrema e de 0 a 10 °C"),
    "h04_zeros_com_neve": ("9,7%", "H04-neve-paineis.md", "dias com produção zero ao meio-dia, com neve acumulada"),
    "h04_zeros_sem_neve": ("1,6%", "H04-neve-paineis.md", "dias com produção zero ao meio-dia, sem neve"),
    "h04_razao": ("3,97", "H04-neve-paineis.md", "razão de proporções (mesma luz prevista) entre dias com e sem neve"),
    "h16_efeito_residencial": ("−56,0%", "H16-consumo-liquido-autoconsumo.md", "queda do consumo residencial por ponto em dias claros contra nublados, 10h–15h"),
    "h16_efeito_empresas": ("−39,3%", "H16-consumo-liquido-autoconsumo.md", "queda do consumo das empresas, mesmo critério"),
    "h16_efeito_todas": ("−39,6%", "H16-consumo-liquido-autoconsumo.md", "queda geral, mesmo critério"),
    "h20_dias_com_venda_mai23": ("96,8%", "H20-posicao-liquida-sazonal.md", "dias de maio/23 em que a carteira vende em ao menos uma hora das 11h às 14h"),
    "h20_dias_com_compra_mai23": ("100%", "H20-posicao-liquida-sazonal.md", "dias de maio/23 em que a carteira compra em todas as horas das 20h às 5h"),
    "h06_quedas": ("767", "H06-capacidade-degraus-mensais.md", "quedas diárias de capacidade nos contratos"),
    "h06_kw_quedas": ("28.024 kW", "H06-capacidade-degraus-mensais.md", "capacidade que saiu nessas quedas"),
    "h06_fracao_com_contrapartida": ("16,2%", "H06-capacidade-degraus-mensais.md", "parte do volume das quedas com alta equivalente no mesmo dia e condado"),
    "h06_kw_altas": ("104.435 kW", "H06-capacidade-degraus-mensais.md", "capacidade que entrou nas altas"),
    "h15_horas_acima_1000": ("Só 2 horas passam de 1.000", "H15-picos-de-preco-reais.md", "horas de preço acima de 1.000 €/MWh"),
    "h08_razao_serie": ("3,36", "H08-custo-desbalanco-ponderado.md", "preço médio das 10% horas mais caras ÷ mediana, série inteira"),
    "h08_razao_crise": ("2,79", "H08-custo-desbalanco-ponderado.md", "mesma razão, ago a nov/2022"),
    "h08_razao_janelas": ("1,95", "H08-custo-desbalanco-ponderado.md", "mesma razão, fev a mai/2023 (janelas de teste)"),
    "h08_fracao_custo_top10": ("17,2%", "H08-custo-desbalanco-ponderado.md", "parte do custo proxy nas 10% horas mais caras (por unidade, modelos A e B)"),
}
