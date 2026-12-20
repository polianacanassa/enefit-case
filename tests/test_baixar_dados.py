"""Checagens estáticas do scripts/baixar_dados.sh (sem rede)."""
import os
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
    assert not re.search(r"KAGGLE_API_TOKEN=[\"']?[A-Za-z0-9_\-]{8,}", texto)  # valor literal
    assert not re.search(r"Bearer\s+[A-Za-z0-9_\-]{16,}", texto)
    assert not re.search(r"\b[0-9a-f]{32,}\b", texto)
    # O token só vem do ambiente.
    assert "${KAGGLE_API_TOKEN:-}" in texto


def test_variavel_documentada_e_vazia_no_env_example():
    linhas = (RAIZ / ".env.example").read_text(encoding="utf-8").splitlines()
    assert "KAGGLE_API_TOKEN=" in linhas


# --- execução com um curl falso (sem rede) -----------------------------------------------

FAKE_CURL = r"""#!/usr/bin/env bash
# Registra os argumentos e o que chegou por stdin; grava um zip válido no --output.
echo "$@" > "$FAKE_LOG/args"
[[ "$*" == *"--config -"* ]] && cat > "$FAKE_LOG/stdin" || : > "$FAKE_LOG/stdin"
while [[ $# -gt 0 ]]; do
  [[ "$1" == "--output" ]] && saida="$2"
  shift
done
python3 -I -c 'import sys,zipfile; zipfile.ZipFile(sys.argv[1],"w").writestr("train.csv","a,b\n1,2\n")' "$saida"
"""


def preparar(tmp_path):
    (tmp_path / "scripts").mkdir()
    copia = tmp_path / "scripts" / "baixar_dados.sh"
    copia.write_text(SCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "curl").write_text(FAKE_CURL, encoding="utf-8")
    (bin_ / "curl").chmod(0o755)
    log = tmp_path / "log"
    log.mkdir()
    return copia, bin_, log


def executar(tmp_path, token_no_ambiente=None):
    copia, bin_, log = preparar(tmp_path)
    env = {k: v for k, v in os.environ.items() if k != "KAGGLE_API_TOKEN"}
    env.update(PATH=f"{bin_}:{env['PATH']}", FAKE_LOG=str(log))
    if token_no_ambiente:
        env["KAGGLE_API_TOKEN"] = token_no_ambiente
    r = subprocess.run(["bash", str(copia)], env=env, capture_output=True, text=True, cwd=tmp_path)
    return r, log


def test_sem_token_baixa_e_extrai_sem_cabecalho(tmp_path):
    r, log = executar(tmp_path)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "data" / "extraido" / "train.csv").read_text() == "a,b\n1,2\n"
    assert (log / "stdin").read_text() == ""
    assert "predict-energy-behavior-of-prosumers" in (log / "args").read_text()


def test_token_do_ambiente_vai_por_stdin_e_nao_nos_argumentos(tmp_path):
    r, log = executar(tmp_path, token_no_ambiente="segredo-de-teste")
    assert r.returncode == 0, r.stderr
    assert "Authorization: Bearer segredo-de-teste" in (log / "stdin").read_text()
    assert "segredo-de-teste" not in (log / "args").read_text()
    assert "segredo-de-teste" not in r.stdout + r.stderr


def test_token_do_dot_env_e_lido_sem_executar_o_arquivo(tmp_path):
    (tmp_path / ".env").write_text(
        'OUTRA=$(touch executado)\nKAGGLE_API_TOKEN="do-dot-env"\r\n', encoding="utf-8"
    )
    r, log = executar(tmp_path)
    assert r.returncode == 0, r.stderr
    assert "Authorization: Bearer do-dot-env" in (log / "stdin").read_text()
    assert not (tmp_path / "executado").exists()


def test_zip_parcial_nao_fica_quando_o_download_falha(tmp_path):
    copia, bin_, log = preparar(tmp_path)
    (bin_ / "curl").write_text(
        "#!/usr/bin/env bash\n"
        'while [[ $# -gt 0 ]]; do [[ "$1" == "--output" ]] && saida="$2"; shift; done\n'
        'echo parcial > "$saida"\nexit 22\n'
    )
    env = {**os.environ, "PATH": f"{bin_}:{os.environ['PATH']}"}
    env.pop("KAGGLE_API_TOKEN", None)
    r = subprocess.run(["bash", str(copia)], env=env, capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode != 0
    assert (tmp_path / "data" / "raw").is_dir()
    assert not list((tmp_path / "data" / "raw").glob("*.zip"))
