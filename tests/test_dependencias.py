"""Guarda para uma vulnerabilidade sem versão corrigida (ver o comentário em requirements.txt)."""
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def test_o_codigo_nao_carrega_modelo_de_arquivo_nem_calcula_shap():
    """CVE-2026-92786 (lightgbm <= 4.7.0): arquivo de modelo malicioso seguido de previsão SHAP."""
    proibido = re.compile(r"pred_contrib|model_file|model_str|load_model")
    achados = [str(a.relative_to(RAIZ)) for pasta in ("src", "app", "scripts") for a in (RAIZ / pasta).rglob("*.py")
               if proibido.search(a.read_text(encoding="utf-8"))]
    assert achados == []
