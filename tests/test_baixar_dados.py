"""Checagens estáticas do scripts/baixar_dados.sh (sem rede)."""
import re
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SCRIPT = RAIZ / "scripts" / "baixar_dados.sh"


def test_sintaxe_do_shell_valida():
    subprocess.run(["bash", "-n", str(SCRIPT)], check=True)


def test_sem_credencial_no_codigo():
    texto = SCRIPT.read_text(encoding="utf-8")
    # Nenhuma atribuição literal ao token, nem valor com cara de chave.
    assert not re.search(r"KAGGLE_API_TOKEN=\S", texto)
    assert not re.search(r"Bearer\s+[A-Za-z0-9_\-]{16,}", texto)
    assert not re.search(r"\b[0-9a-f]{32,}\b", texto)
    # O token só vem do ambiente.
    assert "${KAGGLE_API_TOKEN:-}" in texto


def test_variavel_documentada_e_vazia_no_env_example():
    linhas = (RAIZ / ".env.example").read_text(encoding="utf-8").splitlines()
    assert "KAGGLE_API_TOKEN=" in linhas
