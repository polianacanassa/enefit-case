"""Testes do scripts/auditar_pr.py.

Cada teste monta um repositório Git temporário com um PR e estraga uma coisa por vez.
Os que usam `so_falha` provam que o auditor reprova por aquele motivo e só por ele; os
demais conferem apenas que o PR reprova (ou aprova).

O PR de teste segue o processo: commit 1 (tarefa + código), commit 2 (verificação),
commit 3 (QA + uso de IA). A ordem vale por commit, não por data.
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
PASTA = f"agentes/registro/{PR}"
NOME_ORDEM = "Etapas e código na ordem do processo"


def git(raiz, *args):
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@t", "HOME": str(raiz),
    }
    subprocess.run(["git", *args], cwd=raiz, check=True, capture_output=True, env=env)


def escrever(raiz, rel, texto):
    arq = raiz / rel
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_text(texto, encoding="utf-8")


def commitar(raiz, msg, arquivos=None):
    for rel, texto in (arquivos or {}).items():
        escrever(raiz, rel, texto)
    git(raiz, "add", "-A", "-f")  # -f: também data/ e .env, como quem driblasse o .gitignore
    git(raiz, "commit", "--allow-empty", "-m", msg)


def veredito(v="APROVADO"):
    return f"# Etapa\n\nVeredito: {v}\n"


def uso(agentes, frente=PR):
    linhas = "".join(f"2026-12-20,{frente},{a},modelo,,1,,,estimado,\n" for a in agentes)
    return CABECALHO + "\n" + linhas


AGENTES = ("programador", "verificador", "qa")


def construir(
    raiz,
    *,
    tarefa="# Tarefa\n\nUsa a hipótese H01.\n",
    verificacao=None,
    qa=None,
    uso_ia=None,
    codigo=None,  # arquivos do PR, no commit 1
    base_arquivos=None,  # arquivos que já estão na base (main)
    apagar=(),  # arquivos da base apagados no commit 1
    codigo_na_verificacao=None,
    funcionais_no_qa=None,  # testes do QA, no mesmo commit do qa.md
    depois_do_qa=None,
    qa_antes_da_verificacao=False,
    tudo_num_commit=False,
):
    """Monta o PR. Padrão: PR completo e aprovável."""
    verificacao = veredito() if verificacao is None else verificacao
    qa = veredito("APROVADO COM RESSALVAS") if qa is None else qa
    uso_ia = uso(AGENTES) if uso_ia is None else uso_ia
    git(raiz, "init", "-b", "main")
    commitar(
        raiz,
        "base",
        {
            "README.md": "base\n",
            "hipoteses/H01-teste.md": "# H01\n\nStatus: aprovada\n",
            "hipoteses/H02-outra.md": "# H02\n\nStatus: proposta\n",
            "src/modulo.py": "x = 1\n",
            **(base_arquivos or {}),
        },
    )
    git(raiz, "checkout", "-b", "pr")

    for rel in apagar:
        (raiz / rel).unlink()
    arq_tarefa = {f"{PASTA}/tarefa.md": tarefa, "src/novo.py": "y = 1\n", **(codigo or {})}
    arq_verif = {f"{PASTA}/verificacao.md": verificacao, **(codigo_na_verificacao or {})}
    arq_qa = {f"{PASTA}/qa.md": qa, **(funcionais_no_qa or {})}
    if uso_ia is not False:
        arq_qa["agentes/registro/uso_ia_execucoes.csv"] = uso_ia

    if tudo_num_commit:
        commitar(raiz, "tudo", {**arq_tarefa, **arq_verif, **arq_qa})
    else:
        commitar(raiz, "tarefa e código", arq_tarefa)
        primeiro, segundo = (arq_qa, arq_verif) if qa_antes_da_verificacao else (arq_verif, arq_qa)
        commitar(raiz, "etapa 2", primeiro)
        commitar(raiz, "etapa 3", segundo)
    if depois_do_qa:
        commitar(raiz, "depois do QA", depois_do_qa)
    return raiz


@pytest.fixture
def repo(tmp_path):
    return construir(tmp_path)


def rodar(raiz, testes=TESTES_OK, base="main"):
    checagens = auditar_pr.auditar(PR, raiz, base, testes)
    return {c.nome: c for c in checagens}, all(c.ok for c in checagens)


def so_falha(raiz, trecho, testes=TESTES_OK):
    """Afirma que o PR reprova e que a única checagem em falha é a que contém `trecho`."""
    por_nome, aprovado = rodar(raiz, testes)
    assert not aprovado
    falhas = [n for n, c in por_nome.items() if not c.ok]
    assert len(falhas) == 1 and trecho in falhas[0], {n: por_nome[n].detalhes for n in falhas}


# --- aprovação e arquivos ausentes ------------------------------------------------------


def test_pr_completo_aprova(repo):
    por_nome, aprovado = rodar(repo)
    assert aprovado, {n: c.detalhes for n, c in por_nome.items() if not c.ok}


@pytest.mark.parametrize("arquivo", ["verificacao.md", "qa.md", "tarefa.md"])
def test_etapa_ausente_reprova(repo, arquivo):
    (repo / PASTA / arquivo).unlink()
    por_nome, aprovado = rodar(repo)
    assert not aprovado
    assert not por_nome["Arquivos de etapa (tarefa.md, verificacao.md, qa.md)"].ok


def test_pasta_do_pr_inexistente_reprova(repo):
    checagens = auditar_pr.auditar("PR-99", repo, "main", TESTES_OK)
    assert not all(c.ok for c in checagens)


# --- vereditos ---------------------------------------------------------------------------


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
def test_veredito_ausente_ou_invalido_reprova(tmp_path, conteudo):
    construir(tmp_path, verificacao=conteudo)
    so_falha(tmp_path, "Vereditos")


def test_veredito_reprovado_reprova(tmp_path):
    construir(tmp_path, qa=veredito("REPROVADO"))
    so_falha(tmp_path, "Vereditos")


def test_veredito_repetido_igual_vale(tmp_path):
    construir(tmp_path, qa="Veredito: APROVADO\n\nVeredito: APROVADO\n")
    _, aprovado = rodar(tmp_path)
    assert aprovado


# --- uso de IA ---------------------------------------------------------------------------


@pytest.mark.parametrize("faltante", AGENTES)
def test_sem_linha_de_uso_de_ia_reprova(tmp_path, faltante):
    construir(tmp_path, uso_ia=uso([a for a in AGENTES if a != faltante]))
    so_falha(tmp_path, "uso de IA")


def test_linha_de_uso_de_outra_frente_nao_vale(tmp_path):
    construir(tmp_path, uso_ia=uso(AGENTES, frente="PR-08"))
    so_falha(tmp_path, "uso de IA")


def test_nome_de_agente_so_com_prefixo_nao_vale(tmp_path):
    construir(tmp_path, uso_ia=uso(["programador-revisor", "verificador", "qa"]))
    so_falha(tmp_path, "uso de IA")


def test_agente_com_complemento_depois_de_espaco_vale(tmp_path):
    construir(tmp_path, uso_ia=uso(["programador (sonnet)", "verificador", "qa"]))
    _, aprovado = rodar(tmp_path)
    assert aprovado


def test_sem_csv_de_uso_de_ia_reprova(tmp_path):
    construir(tmp_path, uso_ia=False)
    so_falha(tmp_path, "uso de IA")


# --- testes ------------------------------------------------------------------------------


def test_testes_falhando_reprova(repo):
    so_falha(repo, "Testes", testes=TESTES_FALHAM)


# --- data/ e .env no diff ----------------------------------------------------------------


@pytest.mark.parametrize(
    "caminho",
    ["data/raw/enefit.zip", "data/extraido/train.csv", "data/previsão.csv", ".env", "app/.env", ".env.local"],
)
def test_dados_ou_env_no_diff_reprova(tmp_path, caminho):
    construir(tmp_path, codigo={caminho: "x\n"})
    so_falha(tmp_path, "data/")


@pytest.mark.parametrize("caminho", [".env.example", "src/enefit/data/carga.py"])
def test_arquivos_parecidos_mas_permitidos(tmp_path, caminho):
    construir(tmp_path, codigo={caminho: "x\n"})
    _, aprovado = rodar(tmp_path)
    assert aprovado


def test_arquivo_em_data_staged_sem_commit_reprova(repo):
    escrever(repo, "data/x.csv", "a\n")
    git(repo, "add", "-f", "data/x.csv")
    por_nome, _ = rodar(repo)
    assert not por_nome["Diff sem data/ nem .env"].ok


def test_arquivo_novo_em_data_fora_do_git_reprova(repo):
    escrever(repo, "data/x.csv", "a\n")  # sem add; o .gitignore do projeto o esconderia
    por_nome, _ = rodar(repo)
    assert not por_nome["Diff sem data/ nem .env"].ok


def test_apagar_arquivo_versionado_em_data_nao_reprova(tmp_path):
    construir(tmp_path, base_arquivos={"data/velho.csv": "a\n"}, apagar=["data/velho.csv"])
    _, aprovado = rodar(tmp_path)
    assert aprovado


# --- hipóteses ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "tarefa",
    [
        "Usa H02.\n",  # status proposta
        "Usa H77.\n",  # inexistente
        "Usa H100.\n",  # três dígitos também são conferidos
        "Usa H03.\n",  # status na linha de baixo
    ],
)
def test_hipotese_invalida_reprova(tmp_path, tarefa):
    construir(tmp_path, tarefa=tarefa, base_arquivos={"hipoteses/H03-x.md": "# H03\n\nStatus:\naprovada\n"})
    so_falha(tmp_path, "Hipóteses")


def test_hipotese_de_tres_digitos_aprovada_vale(tmp_path):
    construir(
        tmp_path,
        tarefa="Usa H100.\n",
        base_arquivos={"hipoteses/H100-x.md": "# H100\n\nStatus: aprovada\n"},
    )
    _, aprovado = rodar(tmp_path)
    assert aprovado


def test_tarefa_sem_hipoteses_nao_reprova(tmp_path):
    construir(tmp_path, tarefa="Sem hipótese.\n")
    _, aprovado = rodar(tmp_path)
    assert aprovado


# --- ordem -------------------------------------------------------------------------------


def test_qa_antes_da_verificacao_reprova(tmp_path):
    construir(tmp_path, qa_antes_da_verificacao=True)
    so_falha(tmp_path, "ordem")


def test_tudo_no_mesmo_commit_reprova(tmp_path):
    construir(tmp_path, tudo_num_commit=True)
    so_falha(tmp_path, "ordem")


def test_codigo_alterado_depois_do_qa_reprova(tmp_path):
    construir(tmp_path, depois_do_qa={"src/novo.py": "y = 2\n"})
    so_falha(tmp_path, "ordem")


def test_codigo_no_mesmo_commit_da_verificacao_reprova(tmp_path):
    construir(tmp_path, codigo_na_verificacao={"src/novo.py": "y = 2\n"})
    so_falha(tmp_path, "ordem")


def test_codigo_alterado_sem_commit_reprova(repo):
    escrever(repo, "src/novo.py", "y = 3\n")  # alteração solta depois da verificação
    so_falha(repo, "ordem")


def test_relatorio_depois_do_qa_e_permitido(tmp_path):
    construir(tmp_path, depois_do_qa={f"{PASTA}/relatorio.md": "relatório\n"})
    _, aprovado = rodar(tmp_path)
    assert aprovado


def test_documento_do_processo_depois_do_qa_e_permitido(tmp_path):
    construir(tmp_path, depois_do_qa={"agentes/evolucao-processo.md": "# Evolução\n"})
    _, aprovado = rodar(tmp_path)
    assert aprovado


@pytest.mark.parametrize(
    "caminho", ["agentes/gerar.py", ".claude/agents/qa.md", "docs/nota.md", "scripts/x.sh"]
)
def test_outros_arquivos_depois_do_qa_continuam_reprovando(tmp_path, caminho):
    construir(tmp_path, depois_do_qa={caminho: "x\n"})
    so_falha(tmp_path, "ordem")


FUNCIONAL = "tests/funcionais/test_x.py"


def test_testes_do_qa_no_commit_do_qa_sao_permitidos(tmp_path):
    construir(tmp_path, funcionais_no_qa={FUNCIONAL: "def test_x():\n    pass\n"})
    _, aprovado = rodar(tmp_path)
    assert aprovado


def test_testes_do_qa_antes_do_qa_sao_permitidos(tmp_path):
    construir(tmp_path, codigo_na_verificacao={FUNCIONAL: "def test_x():\n    pass\n"})
    _, aprovado = rodar(tmp_path)
    assert aprovado


def test_teste_do_qa_enfraquecido_depois_do_qa_reprova(tmp_path):
    construir(
        tmp_path,
        funcionais_no_qa={FUNCIONAL: "def test_x():\n    assert 1 == 2\n"},
        depois_do_qa={FUNCIONAL: "def test_x():\n    pass\n"},
    )
    por_nome, aprovado = rodar(tmp_path)
    assert not aprovado
    assert any("alterado depois do qa.md" in d for d in por_nome[NOME_ORDEM].detalhes)


def test_teste_novo_do_qa_depois_do_qa_reprova(tmp_path):
    construir(tmp_path, depois_do_qa={FUNCIONAL: "def test_x():\n    pass\n"})
    so_falha(tmp_path, "ordem")


def test_teste_do_qa_apagado_depois_do_qa_reprova(tmp_path):
    construir(tmp_path, funcionais_no_qa={FUNCIONAL: "def test_x():\n    pass\n"})
    apagar_e_commitar(tmp_path, FUNCIONAL, "apaga teste do QA")
    so_falha(tmp_path, "ordem")


def test_teste_do_qa_alterado_sem_commit_reprova(tmp_path):
    construir(tmp_path, funcionais_no_qa={FUNCIONAL: "def test_x():\n    pass\n"})
    escrever(tmp_path, FUNCIONAL, "def test_x():\n    assert True\n")
    por_nome, aprovado = rodar(tmp_path)
    assert not aprovado
    assert any("não commitada" in d for d in por_nome[NOME_ORDEM].detalhes)


# --- base --------------------------------------------------------------------------------


def test_base_que_parece_opcao_do_git_e_recusada(repo):
    saida = repo / "X...HEAD"
    checagens = auditar_pr.auditar(PR, repo, f"--output={saida}", TESTES_OK)
    assert not all(c.ok for c in checagens)
    assert not saida.exists()


def test_base_inexistente_reprova(repo):
    checagens = auditar_pr.auditar(PR, repo, "branch-que-nao-existe", TESTES_OK)
    assert not all(c.ok for c in checagens)


def test_raiz_relativa_funciona(repo, monkeypatch):
    monkeypatch.chdir(repo.parent)
    checagens = auditar_pr.auditar(PR, Path(repo.name), "main", TESTES_OK)
    assert all(c.ok for c in checagens)


# --- relatório e linha de comando --------------------------------------------------------


def test_relatorio_lista_o_que_faltou(repo):
    (repo / PASTA / "verificacao.md").unlink()
    relatorio, aprovado = auditar_pr.montar_relatorio(PR, auditar_pr.auditar(PR, repo, "main", TESTES_OK))
    assert not aprovado
    assert "REPROVADO PELO PROCESSO" in relatorio
    assert "faltando: verificacao.md" in relatorio


def test_cli_codigo_de_saida(repo, capsys):
    base = ["--raiz", str(repo), "--comando-testes", f"{sys.executable} -c pass"]
    assert auditar_pr.main([PR, *base]) == 0
    assert "APROVADO PELO PROCESSO" in capsys.readouterr().out

    (repo / PASTA / "qa.md").unlink()
    assert auditar_pr.main([PR, *base]) == 1
    assert "REPROVADO PELO PROCESSO" in capsys.readouterr().out


@pytest.mark.parametrize("nome", ["../etc", "PR-1", "pr-01", "PR-01/../x", ""])
def test_nome_de_pr_invalido_e_recusado_com_codigo_1(nome, capsys):
    assert auditar_pr.main([nome]) == 1
    assert "inválido" in capsys.readouterr().err


# --- ordem: remoção de código e etapas não commitadas ------------------------------------


def apagar_e_commitar(raiz, rel, msg):
    (raiz / rel).unlink()
    git(raiz, "add", "-A", "-f")
    git(raiz, "commit", "-m", msg)


def test_codigo_criado_e_apagado_depois_do_qa_reprova(repo):
    # Sem efeito líquido contra a base, mas a versão verificada tinha o arquivo.
    apagar_e_commitar(repo, "src/novo.py", "apaga o que a branch criou")
    so_falha(repo, "ordem")


def test_dado_commitado_e_apagado_na_propria_branch_reprova(tmp_path):
    construir(tmp_path, codigo={"data/raw/x.csv": "a\n"})
    apagar_e_commitar(tmp_path, "data/raw/x.csv", "apaga o dado")
    por_nome, aprovado = rodar(tmp_path)
    assert not aprovado
    assert not por_nome["Diff sem data/ nem .env"].ok  # continua no histórico do PR


def test_codigo_apagado_sem_commit_reprova(repo):
    (repo / "src/novo.py").unlink()
    so_falha(repo, "ordem")


def test_codigo_apagado_antes_da_verificacao_vale(tmp_path):
    construir(tmp_path, apagar=["src/modulo.py"])
    _, aprovado = rodar(tmp_path)
    assert aprovado


@pytest.mark.parametrize("etapa", ["verificacao.md", "qa.md"])
def test_veredito_alterado_sem_commit_reprova(repo, etapa):
    (repo / PASTA / etapa).write_text(veredito("REPROVADO"), encoding="utf-8")  # troca sem commit
    por_nome, aprovado = rodar(repo)
    assert not aprovado
    assert any("não commitada" in d for d in por_nome[NOME_ORDEM].detalhes)


def test_etapa_nova_fora_do_git_reprova(repo):
    (repo / PASTA / "qa.md").unlink()
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "sem qa")
    escrever(repo, f"{PASTA}/qa.md", veredito())  # existe, mas nunca foi commitada
    por_nome, aprovado = rodar(repo)
    assert not aprovado
    assert any("qa.md" in d and "não commitada" in d for d in por_nome[NOME_ORDEM].detalhes)


def test_registro_solto_fora_das_etapas_nao_atrapalha_a_ordem(repo):
    escrever(repo, f"{PASTA}/relatorio.md", "rascunho\n")  # ainda sem commit
    por_nome, _ = rodar(repo)
    assert por_nome[NOME_ORDEM].ok
