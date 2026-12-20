"""Rastreabilidade: cada número de hipótese usado em analises/negocio.md precisa existir no resultado citado."""
from pathlib import Path

import pytest

from analises.numeros_das_hipoteses import NUMEROS

RAIZ = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("nome", sorted(NUMEROS))
def test_numero_existe_no_resultado_citado(nome):
    texto, arquivo, _ = NUMEROS[nome]
    caminho = RAIZ / "hipoteses" / "resultados" / arquivo
    assert caminho.exists(), f"{arquivo} não existe"
    assert texto in caminho.read_text(encoding="utf-8"), f"{nome}: '{texto}' não aparece em {arquivo}"


def test_numeros_do_negocio_md_citam_fontes_existentes():
    md = (RAIZ / "analises" / "negocio.md").read_text(encoding="utf-8")
    for h in ("H04", "H06", "H08", "H15", "H16", "H18", "H20", "H24"):
        assert h in md, f"{h} não é citada em negocio.md"
    for fig in sorted((RAIZ / "analises" / "figuras").glob("*.png")):
        assert fig.name in md, f"figura {fig.name} não é usada em negocio.md"


def test_numeros_calculados_aparecem_no_negocio_md():
    """Os números calculados pelo script que o texto cita devem bater com `numeros_calculados.json` (arredondados como no texto)."""
    import json
    jp = RAIZ / "analises" / "numeros_calculados.json"
    n = json.loads(jp.read_text(encoding="utf-8"))
    md = (RAIZ / "analises" / "negocio.md").read_text(encoding="utf-8")
    pct = lambda x: f"{round(x * 100)}%"
    virg = lambda x, c: f"{x:.{c}f}".replace(".", ",")
    esperados = [pct(n["razao_producao_consumo_mai22"]), pct(n["razao_producao_consumo_mai23"]), virg(n["capacidade_mw_inicio"], 1),
                 virg(n["capacidade_mw_fim"], 1), virg(n["capacidade_residencial_mw_inicio"], 1), virg(n["capacidade_residencial_mw_fim"], 1),
                 virg(n["capacidade_empresas_mw_inicio"], 1), virg(n["capacidade_empresas_mw_fim"], 1),
                 f"{n['pontos_medicao_inicio']:,}".replace(",", "."), f"{n['pontos_medicao_fim']:,}".replace(",", "."),
                 virg(n["res_kwh_ponto_dia_jan22"], 1), virg(n["res_kwh_ponto_dia_jul22"], 1), virg(n["res_razao_inverno_verao_jan22_jul22"], 1),
                 virg(abs(n["emp_variacao_jan22_jan23_pct"]), 1), str(round(n["emp_kwh_ponto_dia_jan22"])), str(round(n["emp_kwh_ponto_dia_jan23"])),
                 virg(abs(n["venda_media_meiodia_mwh_mai23"]), 0), virg(n["compra_media_noite_mwh_mai23"], 0),
                 f"{round(n['dias_com_venda_meiodia_mai23'] * 100)}%"]
    faltando = [e for e in esperados if e not in md]
    assert not faltando, f"valores do JSON ausentes em negocio.md: {faltando}"
