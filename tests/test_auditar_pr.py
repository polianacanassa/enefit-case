"""Testes do scripts/auditar_pr.py.

Cada teste monta um repositório Git temporário com um PR completo e estraga uma
coisa por vez. Os que usam `so_falha` provam que o auditor reprova por aquele motivo
e só por ele; os demais conferem apenas que o PR reprova (ou aprova).
"""
import csv
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

CAMINHO = Path(__file__).resolve().parent.parent / "scripts" / "auditar_pr.py"
spec = importlib.util.spec_from_file_location("auditar_pr", CAMINHO)
auditar_pr = importlib.util.module_from_spec(spec)
sys.modules["auditar_pr"] = auditar_pr
spec.loader.exec_module(auditar_pr)

TESTES_OK = [sys.executable, "-c", "pass"]
TESTES_FALHAM = [sys.executable, "-c", "raise SystemExit(1)"]
CABECALHO = "data,frente,agente,modelo,esforco,tokens_entrada,tokens_saida,usd,fonte,notas"
PR = "PR-07"


def git(raiz, *args, data=None):
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@t", "HOME": str(raiz),
    }
    if data:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = data
    subprocess.run(["git", *args], cwd=raiz, check=True, capture_output=True, env=env)


def escrever(raiz, rel, texto):
    arq = raiz / rel
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_text(texto, encoding="utf-8")


def commitar(raiz, msg, data):
    git(raiz, "add", "-A")
    git(raiz, "commit", "-m", msg, data=data)


def veredito(v="APROVADO"):
    return f"# Etapa\n\nVeredito: {v}\n"


def linha_uso(agente, frente=PR):
    return f"2026-12-20,{frente},{agente},modelo,,1,,,estimado,\n"


@pytest.fixture
def repo(tmp_path):
    """PR completo e aprovável: 3 commits em ordem (tarefa, verificação, QA)."""
    git(tmp_path, "init", "-b", "main")
    escrever(tmp_path, "README.md", "base\n")
    escrever(tmp_path, "hipoteses/H01-teste.md", "# H01\n\nStatus: aprovada\n")
    escrever(tmp_path, "hipoteses/H02-outra.md", "# H02\n\nStatus: proposta\n")
    commitar(tmp_path, "base", "2026-01-01T10:00:00")
    git(tmp_path, "checkout", "-b", "pr")

    pasta = f"agentes/registro/{PR}"
    escrever(tmp_path, f"{pasta}/tarefa.md", "# Tarefa\n\nUsa a hipótese H01.\n")
    commitar(tmp_path, "tarefa", "2026-01-02T10:00:00")
    escrever(tmp_path, f"{pasta}/verificacao.md", veredito())
    commitar(tmp_path, "verificacao", "2026-01-03T10:00:00")
    escrever(tmp_path, f"{pasta}/qa.md", veredito("APROVADO COM RESSALVAS"))
    escrever(
        tmp_path,
        "agentes/registro/uso_ia_execucoes.csv",
        CABECALHO + "\n" + linha_uso("programador") + linha_uso("verificador") + linha_uso("qa"),
    )
    commitar(tmp_path, "qa e uso de IA", "2026-01-04T10:00:00")
    return tmp_path


def rodar(raiz, testes=TESTES_OK):
    checagens = auditar_pr.auditar(PR, raiz, "main", testes)
    return {c.nome: c for c in checagens}, all(c.ok for c in checagens)


def so_falha(raiz, trecho, testes=TESTES_OK):
    """Afirma que o PR reprova e que a única checagem em falha é a que contém `trecho`."""
    por_nome, aprovado = rodar(raiz, testes)
    assert not aprovado
    falhas = [n for n, c in por_nome.items() if not c.ok]
    assert len(falhas) == 1 and trecho in falhas[0], falhas


def test_pr_completo_aprova(repo):
    por_nome, aprovado = rodar(repo)
    assert aprovado, {n: c.detalhes for n, c in por_nome.items() if not c.ok}


def test_sem_verificacao_reprova(repo):
    (repo / f"agentes/registro/{PR}/verificacao.md").unlink()
    por_nome, aprovado = rodar(repo)
    assert not aprovado
    assert not por_nome["Arquivos de etapa (tarefa.md, verificacao.md, qa.md)"].ok


def test_sem_qa_reprova(repo):
    (repo / f"agentes/registro/{PR}/qa.md").unlink()
    _, aprovado = rodar(repo)
    assert not aprovado


def test_sem_tarefa_reprova(repo):
    (repo / f"agentes/registro/{PR}/tarefa.md").unlink()
    _, aprovado = rodar(repo)
    assert not aprovado


def test_pasta_do_pr_inexistente_reprova(repo):
    checagens = auditar_pr.auditar("PR-99", repo, "main", TESTES_OK)
    assert not all(c.ok for c in checagens)


@pytest.mark.parametrize(
    "conteudo",
    [
        "# QA\n\nsem veredito nenhum\n",
        "Veredito: APROVADO | APROVADO COM RESSALVAS | REPROVADO\n",  # modelo não preenchido
        "Veredito:\n",
        "Veredito: PROVAVELMENTE APROVADO\n",
        "Veredito: aprovado\n",
        "Veredito:\nAPROVADO\n",  # o valor precisa estar na mesma linha
        "Veredito: APROVADO\n\nVeredito: REPROVADO\n",  # vereditos conflitantes
    ],
)
def test_veredito_ausente_ou_invalido_reprova(repo, conteudo):
    (repo / f"agentes/registro/{PR}/verificacao.md").write_text(conteudo, encoding="utf-8")
    so_falha(repo, "Vereditos")


def test_veredito_reprovado_reprova(repo):
    (repo / f"agentes/registro/{PR}/qa.md").write_text(veredito("REPROVADO"), encoding="utf-8")
    so_falha(repo, "Vereditos")


@pytest.mark.parametrize("agente", ["programador", "verificador", "qa"])
def test_sem_linha_de_uso_de_ia_reprova(repo, agente):
    csv_path = repo / "agentes/registro/uso_ia_execucoes.csv"
    linhas = [l for l in csv_path.read_text(encoding="utf-8").splitlines() if f",{agente}," not in l]
    csv_path.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    so_falha(repo, "uso de IA")


def test_linha_de_uso_de_outra_frente_nao_vale(repo):
    csv_path = repo / "agentes/registro/uso_ia_execucoes.csv"
    csv_path.write_text(
        CABECALHO + "\n" + "".join(linha_uso(a, "PR-08") for a in ("programador", "verificador", "qa")),
        encoding="utf-8",
    )
    so_falha(repo, "uso de IA")


def test_sem_csv_de_uso_de_ia_reprova(repo):
    (repo / "agentes/registro/uso_ia_execucoes.csv").unlink()
    so_falha(repo, "uso de IA")


def test_testes_falhando_reprova(repo):
    so_falha(repo, "Testes", testes=TESTES_FALHAM)


@pytest.mark.parametrize(
    "caminho",
    ["data/raw/enefit.zip", "data/extraido/train.csv", "data/previsão.csv", ".env", "app/.env", ".env.local"],
)
def test_dados_ou_env_no_diff_reprova(repo, caminho):
    escrever(repo, caminho, "x\n")
    git(repo, "add", "-f", caminho)  # força, como quem driblasse o .gitignore
    git(repo, "commit", "-m", "erro", data="2026-01-05T10:00:00")
    so_falha(repo, "data/")


def test_pasta_data_dentro_de_modulo_nao_e_falso_positivo(repo):
    escrever(repo, "src/enefit/data/carga.py", "x = 1\n")
    commitar(repo, "modulo", "2026-01-05T10:00:00")
    _, aprovado = rodar(repo)
    assert aprovado


def test_env_example_no_diff_e_permitido(repo):
    escrever(repo, ".env.example", "KAGGLE_API_TOKEN=\n")
    commitar(repo, "exemplo", "2026-01-05T10:00:00")
    _, aprovado = rodar(repo)
    assert aprovado


def test_arquivo_em_data_alterado_sem_commit_reprova(repo):
    escrever(repo, "data/x.csv", "a\n")
    git(repo, "add", "-f", "data/x.csv")  # staged, ainda sem commit
    so_falha(repo, "data/")


def test_hipotese_nao_aprovada_reprova(repo):
    (repo / f"agentes/registro/{PR}/tarefa.md").write_text("Usa H02.\n", encoding="utf-8")
    so_falha(repo, "Hipóteses")


def test_hipotese_inexistente_reprova(repo):
    (repo / f"agentes/registro/{PR}/tarefa.md").write_text("Usa H77.\n", encoding="utf-8")
    so_falha(repo, "Hipóteses")


def test_tarefa_sem_hipoteses_nao_reprova(repo):
    (repo / f"agentes/registro/{PR}/tarefa.md").write_text("Sem hipótese.\n", encoding="utf-8")
    _, aprovado = rodar(repo)
    assert aprovado


def test_qa_antes_da_verificacao_reprova(tmp_path):
    git(tmp_path, "init", "-b", "main")
    escrever(tmp_path, "README.md", "base\n")
    commitar(tmp_path, "base", "2026-01-01T10:00:00")
    git(tmp_path, "checkout", "-b", "pr")
    pasta = f"agentes/registro/{PR}"
    escrever(tmp_path, f"{pasta}/tarefa.md", "Tarefa.\n")
    commitar(tmp_path, "tarefa", "2026-01-02T10:00:00")
    escrever(tmp_path, f"{pasta}/qa.md", veredito())  # QA primeiro: fora de ordem
    commitar(tmp_path, "qa", "2026-01-03T10:00:00")
    escrever(tmp_path, f"{pasta}/verificacao.md", veredito())
    escrever(
        tmp_path,
        "agentes/registro/uso_ia_execucoes.csv",
        CABECALHO + "\n" + linha_uso("programador") + linha_uso("verificador") + linha_uso("qa"),
    )
    commitar(tmp_path, "verificacao", "2026-01-04T10:00:00")
    so_falha(tmp_path, "ordem")


def test_base_que_parece_opcao_do_git_e_recusada(repo):
    saida = repo / "X...HEAD"
    checagens = auditar_pr.auditar(PR, repo, f"--output={saida}", TESTES_OK)
    assert not all(c.ok for c in checagens)
    assert not saida.exists()


def test_raiz_relativa_funciona(repo, monkeypatch):
    monkeypatch.chdir(repo.parent)
    checagens = auditar_pr.auditar(PR, Path(repo.name), "main", TESTES_OK)
    assert all(c.ok for c in checagens)


def test_base_inexistente_reprova(repo):
    checagens = auditar_pr.auditar(PR, repo, "branch-que-nao-existe", TESTES_OK)
    assert not all(c.ok for c in checagens)


# --- relatório e linha de comando -------------------------------------------------------


def test_relatorio_lista_o_que_faltou(repo):
    (repo / f"agentes/registro/{PR}/verificacao.md").unlink()
    relatorio, aprovado = auditar_pr.montar_relatorio(PR, auditar_pr.auditar(PR, repo, "main", TESTES_OK))
    assert not aprovado
    assert "REPROVADO PELO PROCESSO" in relatorio
    assert "faltando: verificacao.md" in relatorio


def test_cli_codigo_de_saida(repo, capsys):
    base = ["--raiz", str(repo), "--comando-testes", f"{sys.executable} -c pass"]
    assert auditar_pr.main([PR, *base]) == 0
    assert "APROVADO PELO PROCESSO" in capsys.readouterr().out

    (repo / f"agentes/registro/{PR}/qa.md").unlink()
    assert auditar_pr.main([PR, *base]) == 1
    assert "REPROVADO PELO PROCESSO" in capsys.readouterr().out


@pytest.mark.parametrize("nome", ["../etc", "PR-1", "pr-01", "PR-01/../x", ""])
def test_nome_de_pr_invalido_e_recusado(nome, capsys):
    assert auditar_pr.main([nome]) == 2
    assert "inválido" in capsys.readouterr().err
