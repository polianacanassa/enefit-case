"""QA funcional do PR-01: critérios de aceite e casos extremos.

Tudo roda em repositórios git temporários e com curl falso: sem rede, sem dados reais.
O auditor é chamado como o usuário o chamaria (linha de comando), com --comando-testes true
para não recursar no pytest.
"""
import csv
import os
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
AUDITOR = RAIZ / "scripts" / "auditar_pr.py"
BAIXAR = RAIZ / "scripts" / "baixar_dados.sh"
CAB_EXEC = "data,frente,agente,modelo,esforco,tokens_entrada,tokens_saida,usd,fonte,notas"


def git(cwd, *a):
    subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})


def escrever(raiz, rel, texto):
    p = raiz / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(texto, encoding="utf-8")


def commit(raiz, msg):
    git(raiz, "add", "-A", "-f")
    git(raiz, "commit", "-q", "-m", msg)


def uso(raiz, *agentes, frente="PR-01"):
    linhas = [CAB_EXEC] + [f"2026-01-01,{frente},{a},m,,,,,estimado,x" for a in agentes]
    escrever(raiz, "agentes/registro/uso_ia_execucoes.csv", "\n".join(linhas) + "\n")


def auditar(raiz, *extra, pr="PR-01", base="main"):
    r = subprocess.run(
        [sys.executable, str(AUDITOR), pr, "--raiz", str(raiz), "--base", base,
         "--comando-testes", "true", *extra],
        capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


@pytest.fixture
def pr(tmp_path):
    """PR completo e na ordem: tarefa+código, verificação, QA (cada um em seu commit)."""
    r = tmp_path / "repo"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    escrever(r, "README.md", "x\n")
    commit(r, "base")
    git(r, "checkout", "-q", "-b", "pr")
    escrever(r, "agentes/registro/PR-01/tarefa.md", "# PR-01\n## Hipóteses relacionadas\nNenhuma.\n")
    escrever(r, "scripts/codigo.py", "print(1)\n")
    commit(r, "tarefa e codigo")
    escrever(r, "agentes/registro/PR-01/verificacao.md", "Veredito: APROVADO\n")
    commit(r, "verificacao")
    escrever(r, "agentes/registro/PR-01/qa.md", "Veredito: APROVADO COM RESSALVAS\n")
    uso(r, "programador", "verificador", "qa")
    commit(r, "qa")
    return r


# --- Critério 1: auditor aprova PR completo e reprova os incompletos ---------------------

def test_aprova_pr_completo(pr):
    rc, out = auditar(pr)
    assert rc == 0, out
    assert "APROVADO PELO PROCESSO" in out and "FALHA" not in out


def test_reprova_sem_verificacao(pr):
    (pr / "agentes/registro/PR-01/verificacao.md").unlink()
    commit(pr, "apaga")
    rc, out = auditar(pr)
    assert rc == 1 and "faltando: verificacao.md" in out


@pytest.mark.parametrize("conteudo", [
    "Sem nada de veredito\n",
    "O veredito foi: APROVADO\n",          # veredito no meio da prosa
    "Veredito: TALVEZ\n",
    "Veredito: APROVADO\nVeredito: REPROVADO\n",  # conflito
    "",
])
def test_reprova_sem_veredito_valido(pr, conteudo):
    escrever(pr, "agentes/registro/PR-01/verificacao.md", conteudo)
    commit(pr, "muda")
    rc, out = auditar(pr)
    assert rc == 1 and "verificacao.md" in out


def test_reprova_veredito_reprovado(pr):
    escrever(pr, "agentes/registro/PR-01/qa.md", "Veredito: REPROVADO\n")
    commit(pr, "muda")
    rc, out = auditar(pr)
    assert rc == 1 and "REPROVADO" in out


def test_reprova_sem_linha_de_uso_de_ia(pr):
    uso(pr, "programador", "verificador")  # falta o qa
    commit(pr, "uso")
    rc, out = auditar(pr)
    assert rc == 1 and "sem linha para o agente qa" in out


def test_reprova_uso_de_ia_de_outra_frente(pr):
    uso(pr, "programador", "verificador", "qa", frente="PR-02")
    commit(pr, "uso")
    rc, out = auditar(pr)
    assert rc == 1 and "sem linha" in out


def test_reprova_agente_com_nome_parecido(pr):
    uso(pr, "programador-revisor", "verificador", "qa")
    commit(pr, "uso")
    rc, out = auditar(pr)
    assert rc == 1 and "programador" in out


def test_reprova_sem_csv_de_uso(pr):
    (pr / "agentes/registro/uso_ia_execucoes.csv").unlink()
    commit(pr, "uso")
    rc, out = auditar(pr)
    assert rc == 1


# --- Casos extremos ----------------------------------------------------------------------

def test_codigo_alterado_depois_da_verificacao_reprova(pr):
    escrever(pr, "scripts/codigo.py", "print(2)\n")
    commit(pr, "mexe no codigo")
    rc, out = auditar(pr)
    assert rc == 1 and "ordem" in out.lower()


def test_etapas_no_mesmo_commit_reprovam(tmp_path):
    r = tmp_path / "r"; r.mkdir()
    git(r, "init", "-q", "-b", "main"); escrever(r, "a", "x"); commit(r, "base")
    git(r, "checkout", "-q", "-b", "pr")
    escrever(r, "agentes/registro/PR-01/tarefa.md", "t\n")
    escrever(r, "agentes/registro/PR-01/verificacao.md", "Veredito: APROVADO\n")
    escrever(r, "agentes/registro/PR-01/qa.md", "Veredito: APROVADO\n")
    uso(r, "programador", "verificador", "qa")
    commit(r, "tudo junto")
    rc, out = auditar(r)
    assert rc == 1


def test_codigo_nao_commitado_depois_do_qa_reprova(pr):
    escrever(pr, "scripts/codigo.py", "print(3)\n")  # sujo
    rc, out = auditar(pr)
    assert rc == 1


def test_veredito_alterado_sem_commit_deveria_reprovar(pr):
    escrever(pr, "agentes/registro/PR-01/qa.md", "Veredito: APROVADO\n")  # sujo
    rc, out = auditar(pr)
    assert rc == 1


@pytest.mark.parametrize("caminho", [
    "data/raw/enefit.zip", "data/extraido/ação_médio.csv", ".env", ".env.local",
    "sub/.env",
])
def test_diff_com_dados_ou_env_reprova(pr, caminho):
    escrever(pr, caminho, "x\n")
    commit(pr, "indevido")
    rc, out = auditar(pr)
    assert rc == 1 and "Diff sem data/ nem .env" in out and f"no diff: {caminho}" in out


def test_env_example_e_permitido(pr):
    # .env.example já seria código do PR: recoloca-se verificação e QA depois dele.
    escrever(pr, ".env.example", "KAGGLE_API_TOKEN=\n")
    commit(pr, "exemplo")
    for f in ("verificacao.md", "qa.md"):
        p = pr / "agentes/registro/PR-01" / f
        p.write_text(p.read_text() + "\n", encoding="utf-8")
        commit(pr, f"refaz {f}")
    rc, out = auditar(pr)
    assert rc == 0, out


def test_arquivo_com_acento_fora_de_data_passa(pr):
    escrever(pr, "docs/relatório_çã.md", "x\n")
    commit(pr, "acento")
    for f in ("verificacao.md", "qa.md"):
        p = pr / "agentes/registro/PR-01" / f
        p.write_text(p.read_text() + "\n", encoding="utf-8")
        commit(pr, f"refaz {f}")
    rc, out = auditar(pr)
    assert rc == 0, out


def test_dado_apagado_do_git_nao_reprova(pr):
    # apagar dado versionado em data/ é a limpeza desejada
    git(pr, "checkout", "-q", "main")
    escrever(pr, "data/velho.csv", "x\n"); commit(pr, "dado velho na base")
    git(pr, "checkout", "-q", "pr"); git(pr, "rebase", "-q", "main")
    git(pr, "rm", "-q", "data/velho.csv")
    p = pr / "agentes/registro/PR-01"
    commit(pr, "apaga dado")
    for f in ("verificacao.md", "qa.md"):
        (p / f).write_text((p / f).read_text() + "\n", encoding="utf-8"); commit(pr, f"refaz {f}")
    rc, out = auditar(pr)
    assert "no diff" not in out, out


def _com_hipotese(pr, texto_hip, citar="H01"):
    escrever(pr, "hipoteses/H01-teste.md", texto_hip)
    escrever(pr, "agentes/registro/PR-01/tarefa.md", f"# PR\n## Hipóteses relacionadas\n{citar}\n")
    commit(pr, "hip")


def test_hipotese_nao_aprovada_reprova(pr):
    _com_hipotese(pr, "# H01\nStatus: proposta\n")
    rc, out = auditar(pr)
    assert rc == 1 and "H01: status proposta" in out


def test_hipotese_inexistente_reprova(pr):
    _com_hipotese(pr, "# H01\nStatus: aprovada\n", citar="H99")
    rc, out = auditar(pr)
    assert rc == 1 and "H99" in out


def test_hipotese_aprovada_passa_nessa_checagem(pr):
    _com_hipotese(pr, "# H01\nStatus: aprovada\n")
    rc, out = auditar(pr)
    assert "[OK] Hipóteses citadas existem e estão aprovadas" in out


@pytest.mark.parametrize("base", ["nao-existe", ""])
def test_base_inexistente_reprova_sem_quebrar(pr, base):
    rc, out = auditar(pr, base=base)
    assert rc == 1 and "Traceback" not in out


def test_base_com_cara_de_opcao_nao_vira_opcao_do_git(pr, tmp_path):
    alvo = tmp_path / "x_qa_pr01"
    r = subprocess.run([sys.executable, str(AUDITOR), "PR-01", "--raiz", str(pr),
                        f"--base=--output={alvo}", "--comando-testes", "true"],
                       capture_output=True, text=True)
    assert r.returncode == 1 and "base inválida" in r.stdout
    assert not alvo.exists()


def test_base_separada_com_traco_da_erro_de_argparse_codigo_2(pr, tmp_path):
    # OBSERVACAO: "--base --x" sai com 2 (argparse), fora do contrato 0/1 do auditor.
    rc, out = auditar(pr, base=f"--output={tmp_path / 'x'}")
    assert rc != 0 and "Traceback" not in out


@pytest.mark.parametrize("nome", ["../x", "PR-1", "pr-01", "PR-01/../PR-02", "PR-ab"])
def test_nome_de_pr_invalido(pr, nome):
    rc, out = auditar(pr, pr=nome)
    assert rc == 1 and "Traceback" not in out


def test_pr_sem_nenhuma_pasta_reprova(pr):
    rc, out = auditar(pr, pr="PR-77")
    assert rc == 1 and "Traceback" not in out


def test_testes_falhando_reprova(pr):
    r = subprocess.run([sys.executable, str(AUDITOR), "PR-01", "--raiz", str(pr), "--base", "main",
                        "--comando-testes", "false"], capture_output=True, text=True)
    assert r.returncode == 1 and "[FALHA] Testes passando" in r.stdout


def test_comando_de_testes_inexistente_reprova_sem_quebrar(pr):
    r = subprocess.run([sys.executable, str(AUDITOR), "PR-01", "--raiz", str(pr), "--base", "main",
                        "--comando-testes", "comando-que-nao-existe-xyz"],
                       capture_output=True, text=True)
    assert r.returncode == 1 and "Traceback" not in r.stderr


def test_auditor_nao_altera_o_repositorio(pr):
    antes = subprocess.run(["git", "status", "--porcelain"], cwd=pr, capture_output=True, text=True).stdout
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=pr, capture_output=True, text=True).stdout
    auditar(pr)
    depois = subprocess.run(["git", "status", "--porcelain"], cwd=pr, capture_output=True, text=True).stdout
    assert antes == depois
    assert head == subprocess.run(["git", "rev-parse", "HEAD"], cwd=pr, capture_output=True, text=True).stdout


# --- Critério 2: baixar_dados.sh sem credencial no código --------------------------------

def test_baixar_sem_credencial_no_codigo():
    t = BAIXAR.read_text(encoding="utf-8")
    import re
    assert not re.search(r"KAGGLE_API_TOKEN=[\"']?[A-Za-z0-9_\-]{8,}", t)
    assert not re.search(r"Bearer\s+[A-Za-z0-9_\-]{16,}", t)
    assert not re.search(r"\b[0-9a-f]{32,}\b", t)
    assert "KGAT_" not in t


def test_env_example_sem_valor_e_env_ignorado():
    assert "KAGGLE_API_TOKEN=" in (RAIZ / ".env.example").read_text().splitlines()
    ign = (RAIZ / ".gitignore").read_text().splitlines()
    assert ".env" in ign and "data/" in ign
    r = subprocess.run(["git", "ls-files", ".env", "data"], cwd=RAIZ, capture_output=True, text=True)
    assert r.stdout.strip() == ""


def test_cabecalho_do_uso_ia_csv():
    esperado = ("pr,tarefa_frente,status,complexidade,detalhe_criticidade,escopo_arquivos,escopo_linhas,"
                "revisoes,pct_opus_alto,pct_opus_medio,pct_sonnet,pct_haiku,usd_opus_alto,usd_opus_medio,"
                "usd_sonnet,usd_haiku,usd_total,notas")
    with (RAIZ / "agentes/registro/uso_ia.csv").open(encoding="utf-8") as f:
        assert f.readline().strip() == esperado
    with (RAIZ / "agentes/registro/uso_ia_execucoes.csv").open(encoding="utf-8") as f:
        assert next(csv.reader(f)) == CAB_EXEC.split(",")


# --- baixar_dados.sh com curl falso (sem rede) -------------------------------------------

def _env_sem_token(tmp_path):
    env = {k: v for k, v in os.environ.items() if k != "KAGGLE_API_TOKEN"}
    env["PATH"] = f"{tmp_path / 'bin'}:{os.environ['PATH']}"
    env["LOG"] = str(tmp_path)
    return env


def _rodar_baixar(tmp_path, curl_script, token=None, env_file=None, sem_unzip=False):
    (tmp_path / "scripts").mkdir()
    s = tmp_path / "scripts/baixar_dados.sh"
    s.write_text(BAIXAR.read_text(encoding="utf-8"))
    b = tmp_path / "bin"; b.mkdir()
    (b / "curl").write_text(curl_script); (b / "curl").chmod(0o755)
    path = f"{b}:{os.environ['PATH']}"
    if sem_unzip:
        # PATH mínimo só com os binários necessários, sem unzip
        mini = tmp_path / "mini"; mini.mkdir()
        for n in ("bash", "mkdir", "dirname", "grep", "cut", "tr", "rm", "mv", "find", "sort", "python3",
                  "cat", "printf", "echo"):
            w = next((c for c in (f"/usr/bin/{n}", f"/bin/{n}", f"/usr/local/bin/{n}")
                      if os.path.exists(c)), "")
            if w:
                (mini / n).symlink_to(w)
        path = f"{b}:{mini}"
    env = {k: v for k, v in os.environ.items() if k != "KAGGLE_API_TOKEN"}
    env["PATH"] = path
    env["LOG"] = str(tmp_path)
    if token:
        env["KAGGLE_API_TOKEN"] = token
    if env_file is not None:
        (tmp_path / ".env").write_text(env_file, encoding="utf-8")
    return subprocess.run(["bash", str(s)], env=env, capture_output=True, text=True, cwd=tmp_path)


CURL_OK = r"""#!/usr/bin/env bash
echo "$@" > "$LOG/args"
[[ "$*" == *"--config -"* ]] && cat > "$LOG/stdin" || : > "$LOG/stdin"
while [[ $# -gt 0 ]]; do [[ "$1" == "--output" ]] && o="$2"; shift; done
python3 -I -c 'import sys,zipfile; z=zipfile.ZipFile(sys.argv[1],"w"); z.writestr("train.csv","a\n1\n"); z.writestr("ação.csv","b\n2\n")' "$o"
"""


def test_baixar_sem_token_sem_cabecalho_e_extrai(tmp_path):
    r = _rodar_baixar(tmp_path, CURL_OK)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "data/raw/enefit.zip").is_file()
    assert (tmp_path / "data/extraido/train.csv").is_file()
    assert (tmp_path / "data/extraido/ação.csv").is_file()
    assert (tmp_path / "stdin").read_text() == ""


def test_baixar_com_token_envia_bearer_sem_vazar(tmp_path):
    r = _rodar_baixar(tmp_path, CURL_OK, token="tok-secreto-123")
    assert r.returncode == 0, r.stderr
    assert "Authorization: Bearer tok-secreto-123" in (tmp_path / "stdin").read_text()
    assert "tok-secreto-123" not in (tmp_path / "args").read_text()
    assert "tok-secreto-123" not in r.stdout + r.stderr


def test_baixar_token_via_dot_env_sem_executar(tmp_path):
    r = _rodar_baixar(tmp_path, CURL_OK, env_file="X=$(touch pwned)\nKAGGLE_API_TOKEN='abc'\n")
    assert r.returncode == 0, r.stderr
    assert "Bearer abc" in (tmp_path / "stdin").read_text()
    assert not (tmp_path / "pwned").exists()


def test_baixar_ambiente_vence_dot_env(tmp_path):
    r = _rodar_baixar(tmp_path, CURL_OK, token="do-ambiente", env_file="KAGGLE_API_TOKEN=do-arquivo\n")
    assert "Bearer do-ambiente" in (tmp_path / "stdin").read_text()


def test_baixar_dot_env_sem_a_variavel_segue_sem_cabecalho(tmp_path):
    r = _rodar_baixar(tmp_path, CURL_OK, env_file="OUTRA=1\n")
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "stdin").read_text() == ""


def test_baixar_curl_falha_nao_deixa_zip_nem_extrai(tmp_path):
    curl = ("#!/usr/bin/env bash\nwhile [[ $# -gt 0 ]]; do [[ \"$1\" == \"--output\" ]] && o=\"$2\"; shift; done\n"
            "echo lixo > \"$o\"; exit 6\n")
    r = _rodar_baixar(tmp_path, curl)
    assert r.returncode != 0
    assert not list((tmp_path / "data/raw").glob("*"))
    assert not list((tmp_path / "data/extraido").glob("*"))


def test_baixar_resposta_que_nao_e_zip_falha_sem_derrubar_zip_bom(tmp_path):
    curl = ("#!/usr/bin/env bash\nwhile [[ $# -gt 0 ]]; do [[ \"$1\" == \"--output\" ]] && o=\"$2\"; shift; done\n"
            "echo '<html>login</html>' > \"$o\"\n")
    primeiro = _rodar_baixar(tmp_path, CURL_OK)  # deixa um zip bom em data/raw
    assert primeiro.returncode == 0, primeiro.stderr
    bom = (tmp_path / "data/raw/enefit.zip").read_bytes()
    (tmp_path / "data/extraido/train.csv").unlink()

    (tmp_path / "bin/curl").write_text(curl)  # agora o servidor devolve uma página, não um zip
    r = subprocess.run(["bash", str(tmp_path / "scripts/baixar_dados.sh")],
                       env=_env_sem_token(tmp_path),
                       capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode != 0
    assert (tmp_path / "data/raw/enefit.zip").read_bytes() == bom  # o zip bom foi preservado
    assert not (tmp_path / "data/raw/enefit.zip.parcial").exists()
    assert not (tmp_path / "data/extraido/train.csv").exists()


def test_baixar_sem_unzip_usa_python(tmp_path):
    r = _rodar_baixar(tmp_path, CURL_OK, sem_unzip=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert (tmp_path / "data/extraido/train.csv").is_file()


def test_baixar_roda_de_outro_diretorio_e_duas_vezes(tmp_path):
    r1 = _rodar_baixar(tmp_path, CURL_OK)
    assert r1.returncode == 0
    r2 = subprocess.run(["bash", str(tmp_path / "scripts/baixar_dados.sh")],
                        env=_env_sem_token(tmp_path),
                        capture_output=True, text=True, cwd="/")
    assert r2.returncode == 0, r2.stderr


def test_baixar_resposta_que_nao_e_zip_falha_tambem_sem_unzip(tmp_path):
    curl = ("#!/usr/bin/env bash\nwhile [[ $# -gt 0 ]]; do [[ \"$1\" == \"--output\" ]] && o=\"$2\"; shift; done\n"
            "echo '<html>login</html>' > \"$o\"\n")
    r = _rodar_baixar(tmp_path, curl, sem_unzip=True)
    assert r.returncode != 0
    assert not (tmp_path / "data/raw/enefit.zip").exists()
    assert "não é um zip" in r.stderr


# --- Revisões 3 a 5: ordem com código apagado, etapa suja, histórico da branch -----------

def _refaz_etapas(pr):
    for f in ("verificacao.md", "qa.md"):
        p = pr / "agentes/registro/PR-01" / f
        p.write_text(p.read_text() + "\n", encoding="utf-8")
        commit(pr, f"refaz {f}")


def test_codigo_apagado_depois_da_verificacao_reprova(pr):
    git(pr, "rm", "-q", "scripts/codigo.py")
    commit(pr, "apaga codigo")
    rc, out = auditar(pr)
    assert rc == 1 and "ordem" in out.lower()


def test_codigo_apagado_e_etapas_refeitas_aprova(pr):
    git(pr, "rm", "-q", "scripts/codigo.py")
    commit(pr, "apaga codigo")
    _refaz_etapas(pr)
    rc, out = auditar(pr)
    assert rc == 0, out


def test_codigo_apagado_nao_commitado_reprova(pr):
    (pr / "scripts/codigo.py").unlink()
    rc, out = auditar(pr)
    assert rc == 1


@pytest.mark.parametrize("etapa", ["verificacao.md", "qa.md"])
def test_etapa_alterada_sem_commit_reprova(pr, etapa):
    p = pr / "agentes/registro/PR-01" / etapa
    p.write_text(p.read_text() + "texto novo\n", encoding="utf-8")
    rc, out = auditar(pr)
    assert rc == 1 and "não commitada" in out


def test_etapa_nova_fora_do_git_reprova(pr):
    # qa.md existe no disco mas nunca foi commitado
    git(pr, "rm", "-q", "--cached", "agentes/registro/PR-01/qa.md")
    git(pr, "commit", "-q", "-m", "tira qa do indice")
    rc, out = auditar(pr)
    assert rc == 1


def test_teste_funcional_antes_do_qa_e_aceito(tmp_path):
    r = tmp_path / "r"; r.mkdir()
    git(r, "init", "-q", "-b", "main"); escrever(r, "a", "x"); commit(r, "base")
    git(r, "checkout", "-q", "-b", "pr")
    escrever(r, "agentes/registro/PR-01/tarefa.md", "t\n"); escrever(r, "scripts/c.py", "1\n")
    commit(r, "tarefa e codigo")
    escrever(r, "agentes/registro/PR-01/verificacao.md", "Veredito: APROVADO\n"); commit(r, "verif")
    escrever(r, "tests/funcionais/test_x.py", "def test_x(): pass\n")
    escrever(r, "agentes/registro/PR-01/qa.md", "Veredito: APROVADO\n")
    uso(r, "programador", "verificador", "qa"); commit(r, "qa com testes")
    rc, out = auditar(r)
    assert rc == 0, out


def test_teste_funcional_alterado_depois_do_qa_reprova(pr):
    escrever(pr, "tests/funcionais/test_x.py", "def test_x(): pass\n")
    commit(pr, "teste depois do qa")
    rc, out = auditar(pr)
    assert rc == 1 and "depois do qa.md" in out


def test_teste_funcional_nao_commitado_reprova(pr):
    escrever(pr, "tests/funcionais/test_novo.py", "def test_x(): pass\n")  # fora do Git
    rc, out = auditar(pr)
    assert rc == 1 and "não commitada" in out


def test_teste_funcional_apagado_depois_do_qa_reprova(tmp_path):
    r = tmp_path / "r"; r.mkdir()
    git(r, "init", "-q", "-b", "main"); escrever(r, "a", "x"); commit(r, "base")
    git(r, "checkout", "-q", "-b", "pr")
    escrever(r, "agentes/registro/PR-01/tarefa.md", "t\n"); escrever(r, "tests/funcionais/test_x.py", "1\n")
    commit(r, "tarefa")
    escrever(r, "agentes/registro/PR-01/verificacao.md", "Veredito: APROVADO\n"); commit(r, "verif")
    escrever(r, "agentes/registro/PR-01/qa.md", "Veredito: APROVADO\n")
    uso(r, "programador", "verificador", "qa"); commit(r, "qa")
    git(r, "rm", "-q", "tests/funcionais/test_x.py"); commit(r, "apaga teste")
    rc, out = auditar(r)
    assert rc == 1


@pytest.mark.parametrize("caminho", ["data/raw/x.csv", ".env", "data/extraido/ação.csv"])
def test_arquivo_proibido_criado_e_apagado_na_branch_reprova(pr, caminho):
    escrever(pr, caminho, "segredo-ou-dado\n"); commit(pr, "entra")
    git(pr, "rm", "-q", "-f", caminho); commit(pr, "sai")
    _refaz_etapas(pr)
    rc, out = auditar(pr)
    assert rc == 1 and f"no diff: {caminho}" in out


def test_proibido_nao_commitado_e_nao_ignorado_reprova(pr):
    escrever(pr, ".env", "KAGGLE_API_TOKEN=x\n")  # sem .gitignore no repo de teste
    rc, out = auditar(pr)
    assert rc == 1 and "no diff: .env" in out


# --- baixar_dados.sh: zip inválido e .env variados ----------------------------------------

def test_baixar_zip_truncado_nao_derruba_zip_bom(tmp_path):
    curl_trunc = ("#!/usr/bin/env bash\nwhile [[ $# -gt 0 ]]; do [[ \"$1\" == \"--output\" ]] && o=\"$2\"; shift; done\n"
                  "python3 -I -c 'import sys,zipfile; zipfile.ZipFile(sys.argv[1],\"w\").writestr(\"a.csv\",\"x\"*5000)' \"$o\"\n"
                  "head -c 60 \"$o\" > \"$o.t\"; mv \"$o.t\" \"$o\"\n")
    assert _rodar_baixar(tmp_path, CURL_OK).returncode == 0
    bom = (tmp_path / "data/raw/enefit.zip").read_bytes()
    (tmp_path / "bin/curl").write_text(curl_trunc)
    r = subprocess.run(["bash", str(tmp_path / "scripts/baixar_dados.sh")], env=_env_sem_token(tmp_path),
                       capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode != 0
    assert (tmp_path / "data/raw/enefit.zip").read_bytes() == bom
    assert not (tmp_path / "data/raw/enefit.zip.parcial").exists()


# ACHADO (baixa): o .env só é lido em "KAGGLE_API_TOKEN=..." colado na margem esquerda, sem
# "export", sem recuo e sem comentário na mesma linha. Documentado como xfail, não corrigido aqui.
XFAIL_ENV = pytest.mark.xfail(reason="achado: formato de .env não suportado pelo baixar_dados.sh")


@pytest.mark.parametrize("env_file,esperado", [
    pytest.param("export KAGGLE_API_TOKEN=abc\n", "abc", marks=XFAIL_ENV),
    ("# KAGGLE_API_TOKEN=comentado\nKAGGLE_API_TOKEN=real\n", "real"),
    ("KAGGLE_API_TOKEN=com=igual==\n", "com=igual=="),
    pytest.param("  KAGGLE_API_TOKEN=indentado\n", "indentado", marks=XFAIL_ENV),
    pytest.param("KAGGLE_API_TOKEN=abc # comentario\n", "abc", marks=XFAIL_ENV),
    ("KAGGLE_API_TOKEN=\n", ""),
    ("# KAGGLE_API_TOKEN=so-comentario\n", ""),
])
def test_baixar_dot_env_variantes(tmp_path, env_file, esperado):
    r = _rodar_baixar(tmp_path, CURL_OK, env_file=env_file)
    assert r.returncode == 0, r.stderr
    stdin = (tmp_path / "stdin").read_text()
    assert stdin == (f'header = "Authorization: Bearer {esperado}"\n' if esperado else "")
    assert not (tmp_path / "pwned").exists()


# --- Revisão 6: documentos do processo (agentes/*.md) depois do QA ------------------------

def test_documento_do_processo_depois_do_qa_aprova(pr):
    escrever(pr, "agentes/evolucao-processo.md", "# Evolução\n")
    commit(pr, "documento do processo")
    rc, out = auditar(pr)
    assert rc == 0, out


def test_documento_do_processo_nao_commitado_aprova(pr):
    escrever(pr, "agentes/evolucao-processo.md", "# Evolução\n")
    rc, out = auditar(pr)
    assert rc == 0, out


@pytest.mark.parametrize("caminho", [
    "scripts/outro.py", "scripts/novo.sh", "src/modulo.py", ".claude/agents/x.md",
    "docs/guia.md", "agentes/script.py", "agentes/notas.txt", "README.md",
])
def test_codigo_ou_doc_de_codigo_depois_do_qa_reprova(pr, caminho):
    escrever(pr, caminho, "conteudo\n")
    commit(pr, "mexe depois do qa")
    rc, out = auditar(pr)
    assert rc == 1 and "ordem" in out.lower(), out


def test_codigo_alterado_com_documento_do_processo_reprova(pr):
    escrever(pr, "agentes/evolucao-processo.md", "# Evolução\n")
    escrever(pr, "scripts/codigo.py", "print(2)\n")
    commit(pr, "doc e codigo")
    rc, out = auditar(pr)
    assert rc == 1 and "ordem" in out.lower(), out
