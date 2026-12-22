"""Checagens estáticas do Docker: sem segredo, sem dados na imagem, sem root."""
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def ler(nome):
    return (RAIZ / nome).read_text(encoding="utf-8")


def test_dockerfile_roda_sem_root():
    linhas = [l.strip() for l in ler("Dockerfile").splitlines() if l.strip() and not l.strip().startswith("#")]
    usuarios = [l for l in linhas if l.startswith("USER ")]
    assert usuarios and usuarios[-1] != "USER root" and usuarios[-1] != "USER 0"


def test_dockerfile_sem_segredo_nem_copia_de_dados_ou_env():
    d = ler("Dockerfile")
    assert not re.search(r"(?im)^\s*(ENV|ARG)\s+\S*(TOKEN|SECRET|PASSWORD|KEY)", d)
    assert not re.search(r"(?im)^\s*COPY\s+.*(\.env|data|resultados)\b", d)
    assert "COPY . " not in d


def test_dockerignore_exclui_dados_e_env():
    ig = ler(".dockerignore").splitlines()
    for item in ("data", ".env", ".git", "resultados"):
        assert item in ig
    assert "!.env.example" in ig


def test_compose_sem_token_escrito_e_com_os_dois_servicos():
    c = ler("docker-compose.yml")
    assert "KAGGLE_API_TOKEN: ${KAGGLE_API_TOKEN:-}" in c
    assert not re.search(r"KAGGLE_API_TOKEN:[ \t]+[^$\s]", c)
    assert "job:" in c and "painel:" in c
    assert "env_file" not in c  # o .env não é copiado para dentro do container


def test_painel_monta_resultados_somente_leitura_e_publica_so_no_localhost():
    c = ler("docker-compose.yml")
    assert "resultados:/app/resultados:ro" in c
    assert '"127.0.0.1:8501:8501"' in c


def test_env_example_documenta_o_token_sem_valor():
    assert re.search(r"(?m)^KAGGLE_API_TOKEN=$", ler(".env.example"))


def test_requirements_tem_o_que_o_painel_usa():
    r = ler("requirements.txt")
    for pacote in ("streamlit", "pandas", "pyarrow"):
        assert pacote in r


def test_regressao_3_painel_nunca_tenta_baixar_a_imagem_do_docker_hub():
    c = ler("docker-compose.yml")
    bloco = c[c.index("  painel:"):c.index("volumes:\n  dados:")]
    assert re.search(r"(?m)^    pull_policy:\s*never\b", bloco)
    assert "build:" not in bloco  # a imagem vem do serviço job


def test_dockerfile_instala_a_libgomp_que_o_lightgbm_exige():
    assert re.search(r"apt-get install [^\n]*\blibgomp1\b", ler("Dockerfile"))


def test_compose_painel_so_sobe_se_o_job_terminar_com_sucesso():
    c = ler("docker-compose.yml")
    bloco = c[c.index("  painel:"):c.index("volumes:\n  dados:")]
    assert "job: {condition: service_completed_successfully}" in bloco
