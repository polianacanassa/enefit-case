"""Rastreabilidade das análises de negócio (PR-05).

1. Cada número de hipótese precisa existir no resultado citado e aparecer no texto de `negocio.md` na forma registrada.
2. Cada número calculado pelo script precisa aparecer em `negocio.md` dentro de uma frase com contexto (não só como dígitos soltos).
3. Toda figura precisa ser usada no texto.
"""
import json
import re
from pathlib import Path

import pytest

from analises.numeros_das_hipoteses import NUMEROS, valor

RAIZ = Path(__file__).resolve().parent.parent
MD = (RAIZ / "analises" / "negocio.md").read_text(encoding="utf-8")


def contem(texto: str, frase: str) -> bool:
    """Frase inteira, sem dígito, vírgula ou ponto colado antes (para "9,7%" não casar com "19,7%")."""
    return re.search(r"(?<![\d,.])" + re.escape(frase), texto) is not None


@pytest.mark.parametrize("nome", sorted(NUMEROS))
def test_numero_existe_no_resultado_citado(nome):
    texto, arquivo, _, _ = NUMEROS[nome]
    caminho = RAIZ / "hipoteses" / "resultados" / arquivo
    assert caminho.exists(), f"{arquivo} não existe"
    assert texto in caminho.read_text(encoding="utf-8"), f"{nome}: '{texto}' não aparece em {arquivo}"


@pytest.mark.parametrize("nome", sorted(n for n, v in NUMEROS.items() if v[3]))
def test_numero_aparece_no_negocio_md_na_forma_registrada(nome):
    assert contem(MD, NUMEROS[nome][3]), f"{nome}: '{NUMEROS[nome][3]}' não aparece em negocio.md"


def test_valores_lidos_pelas_figuras_batem_com_o_texto():
    """As figuras leem `valor(nome)`; o arredondamento do texto precisa vir do mesmo número."""
    assert round(abs(valor("h18_inclinacao_pct_por_grau")), 1) == 4.1
    assert round(abs(valor("h24_faixa_menor_10")), 1) == 7.0 and round(abs(valor("h24_faixa_10_a_0")), 1) == 4.7
    assert (valor("h04_zeros_com_neve"), valor("h04_zeros_sem_neve")) == (9.7, 1.6)
    assert round(valor("h16_efeito_residencial")) == -56 and round(valor("h16_efeito_empresas")) == -39
    assert (valor("h08_razao_serie"), valor("h08_razao_crise"), valor("h08_razao_janelas")) == (3.36, 2.79, 1.95)
    assert valor("h06_kw_quedas") == 28024 and valor("h06_kw_altas") == 104435


def test_numeros_calculados_aparecem_no_negocio_md_com_contexto():
    n = json.loads((RAIZ / "analises" / "numeros_calculados.json").read_text(encoding="utf-8"))
    v = lambda x, c=1: f"{x:.{c}f}".replace(".", ",")
    pct = lambda x: f"{round(x * 100)}%"
    milhar = lambda x: f"{x:,}".replace(",", ".")
    cap = lambda a, b: f"+{round(100 * (b / a - 1))}%"
    frases = [
        f"passou de {pct(n['razao_producao_consumo_mai22'])} do consumo em maio de 2022 para {pct(n['razao_producao_consumo_mai23'])} em maio de 2023",
        f"em média {abs(n['venda_media_meiodia_mwh_mai23']):.0f} MWh por hora entre 11h e 14h; em maio de 2022 eram {abs(n['venda_media_meiodia_mwh_mai22']):.0f} MWh",
        f"em média {n['compra_media_noite_mwh_mai23']:.0f} MWh por hora entre 20h e 5h",
        f"passou de {v(n['capacidade_mw_inicio'])} MW para {v(n['capacidade_mw_fim'])} MW ({cap(n['capacidade_mw_inicio'], n['capacidade_mw_fim'])})",
        f"de {v(n['capacidade_residencial_mw_inicio'])} para {v(n['capacidade_residencial_mw_fim'])} MW ({cap(n['capacidade_residencial_mw_inicio'], n['capacidade_residencial_mw_fim'])})",
        f"de {v(n['capacidade_empresas_mw_inicio'])} para {v(n['capacidade_empresas_mw_fim'])} MW ({cap(n['capacidade_empresas_mw_inicio'], n['capacidade_empresas_mw_fim'])})",
        f"de {milhar(n['pontos_medicao_inicio'])} para {milhar(n['pontos_medicao_fim'])} ({cap(n['pontos_medicao_inicio'], n['pontos_medicao_fim'])})",
        f"consumia {v(n['res_kwh_ponto_dia_jan22'])} kWh por dia; em julho, {v(n['res_kwh_ponto_dia_jul22'])} kWh ({v(n['res_razao_inverno_verao_jan22_jul22'])} vezes menos)",
        f"Em dezembro de 2022 o valor foi de {v(n['res_kwh_ponto_dia_dez22'])} kWh",
        f"consumia {round(n['emp_kwh_ponto_dia_jan22'])} kWh por dia em janeiro de 2022 e {round(n['emp_kwh_ponto_dia_jan23'])} kWh em janeiro de 2023 (−{abs(n['emp_variacao_jan22_jan23_pct']):.1f}%".replace(".", ","),
        f"variaram −{abs(n['res_variacao_jan22_jan23_pct']):.1f}%".replace(".", ","),
        f"({round(n['emp_kwh_ponto_dia_jul22'])} kWh por ponto em julho de 2022, contra {round(n['emp_kwh_ponto_dia_jan22'])} em janeiro)",
        f"cobriu menos de 1% do consumo ({v(n['razao_producao_consumo_dez22'] * 100)}%)",
    ]
    faltando = [f for f in frases if not contem(MD, f)]
    assert not faltando, f"frases com números do JSON ausentes em negocio.md: {faltando}"


def test_todas_as_figuras_sao_usadas_e_as_citadas_existem():
    figuras = {f.name for f in (RAIZ / "analises" / "figuras").glob("*.png")}
    for nome in figuras:
        assert nome in MD, f"figura {nome} não é usada em negocio.md"
    for citada in re.findall(r"\(figuras/([^)]+\.png)\)", MD):
        assert citada in figuras, f"negocio.md cita {citada}, que não existe"


def test_valor_recusa_texto_com_mais_de_um_numero():
    with pytest.raises(ValueError):
        valor("h15_zero_ou_negativo_abr_mai")
