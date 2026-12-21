"""QA funcional do PR-05: análises de negócio (`analises/`).

Parte sintética: DataFrames mínimos, sem `data/`.
Parte real: usa data/extraido/ e é pulada (skip) quando a pasta não existe.
O gerador é chamado como o usuário o chama (`python -I analises/gerar_analises.py <dados> <saida>`),
sempre com saída numa pasta temporária.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from analises import calculos as calc  # noqa: E402

DADOS = RAIZ / "data" / "extraido"
precisa_dados = pytest.mark.skipif(not (DADOS / "train.csv").exists(), reason="data/extraido ausente")
NEGOCIO = (RAIZ / "analises" / "negocio.md").read_text(encoding="utf-8")
FIGURAS = ["a_producao_e_risco", "b_efeito_do_tempo", "c_consumo_liquido",
           "d_empresas_e_residencias", "e_capacidade_instalada", "f_preco"]


def _treino(mes, venda):
    """Um dia do mês, 24 horas; consumo 10 e produção 5 (compra) ou 20 (venda) em todas as horas."""
    h = pd.date_range(f"{mes}-02", periods=24, freq="h")
    linhas = []
    for d in h:
        linhas.append({"datetime": d, "is_consumption": 1, "target": 10.0})
        linhas.append({"datetime": d, "is_consumption": 0, "target": 20.0 if venda else 5.0})
    return pd.DataFrame(linhas)


# ---------- critérios de aceite sobre negocio.md ----------
def test_secoes_a_a_f_e_pendente_final():
    titulos = re.findall(r"^## (\w)\. (.+)$", NEGOCIO, flags=re.M)
    assert [t[0] for t in titulos] == list("abcdefg")
    assert titulos[-1][1].startswith("Erro em euros por hora do dia")
    secao_g = NEGOCIO.split("## g.")[1]
    assert "PENDENTE" in secao_g and "PR-04" in secao_g


@pytest.mark.parametrize("letra,nome", list(zip("abcdef", FIGURAS)))
def test_secao_tem_numero_forte_figura_e_fonte(letra, nome):
    secao = NEGOCIO.split(f"## {letra}. ")[1].split("\n---")[0]
    assert "**Número forte:" in secao
    assert "**Fonte:**" in secao
    m = re.search(r"!\[[^\]]*\]\(figuras/([^)]+)\)", secao)
    assert m and m.group(1) == f"{nome}.png"
    assert (RAIZ / "analises" / "figuras" / m.group(1)).stat().st_size > 5000


def test_links_de_hipoteses_existem():
    for rel in set(re.findall(r"\]\((\.\./[^)#]+)\)", NEGOCIO)):
        assert (RAIZ / "analises" / rel).resolve().exists(), rel


def test_nada_de_data_no_git():
    r = subprocess.run(["git", "ls-files", "data"], cwd=RAIZ, capture_output=True, text=True)
    if r.returncode != 0:
        pytest.skip("sem git")
    assert r.stdout.strip() == ""


# ---------- casos extremos sintéticos ----------
def test_mes_sem_dias_de_venda_da_zero():
    assert calc.fracao_dias_com_venda(_treino("2023-05", venda=False), "2023-05") == 0.0


def test_mes_com_venda_em_todos_os_dias_da_um():
    assert calc.fracao_dias_com_venda(_treino("2023-05", venda=True), "2023-05") == 1.0


def test_fracao_de_venda_em_mes_ausente_nao_devolve_numero_silencioso():
    # comportamento observado: mes ausente -> KeyError (unstack sem colunas), nunca um valor falso
    with pytest.raises(Exception):
        calc.fracao_dias_com_venda(_treino("2023-05", venda=True), "2022-05")


def test_variacao_percentual_basica():
    assert calc.variacao_percentual(100, 85) == pytest.approx(-15.0)


def _gera(dados, saida):
    return subprocess.run([sys.executable, "-I", str(RAIZ / "analises" / "gerar_analises.py"), str(dados), str(saida)],
                          cwd=RAIZ, capture_output=True, text=True)


def test_pasta_de_dados_inexistente_falha_sem_gravar_json(tmp_path):
    r = _gera(tmp_path / "nao_existe", tmp_path / "saida")
    assert r.returncode != 0 and "FileNotFoundError" in r.stderr
    assert not (tmp_path / "saida" / "numeros_calculados.json").exists()


# ---------- parte real ----------
@precisa_dados
def test_gerador_ponta_a_ponta_reproduz_json_e_figuras(tmp_path):
    r = _gera(DADOS, tmp_path)
    assert r.returncode == 0, r.stderr[-500:]
    for n in FIGURAS:
        assert (tmp_path / "figuras" / f"{n}.png").stat().st_size > 5000
    novo = json.loads((tmp_path / "numeros_calculados.json").read_text(encoding="utf-8"))
    velho = json.loads((RAIZ / "analises" / "numeros_calculados.json").read_text(encoding="utf-8"))
    assert novo == velho
    assert sorted(p.name for p in tmp_path.iterdir()) == ["figuras", "numeros_calculados.json"]


@precisa_dados
@pytest.mark.parametrize("quebra", ["sem_mai22", "preco_duplicado", "preco_buraco"])
def test_dados_degradados_falham_com_erro_e_sem_json(tmp_path, quebra):
    d = tmp_path / "dados"; d.mkdir()
    tr = pd.read_csv(DADOS / "train.csv"); cl = pd.read_csv(DADOS / "client.csv"); pr = pd.read_csv(DADOS / "electricity_prices.csv")
    if quebra == "sem_mai22":
        tr = tr[tr.datetime >= "2022-06-01"]
    elif quebra == "preco_duplicado":
        pr = pd.concat([pr, pr.iloc[[100]]])
    else:
        pr = pr.drop(pr.index[300])
    tr.to_csv(d / "train.csv", index=False); cl.to_csv(d / "client.csv", index=False); pr.to_csv(d / "electricity_prices.csv", index=False)
    r = _gera(d, tmp_path / "saida")
    assert r.returncode != 0
    assert not (tmp_path / "saida" / "numeros_calculados.json").exists()
    if quebra != "sem_mai22":
        assert "ValueError" in r.stderr   # a guarda de preços barra com mensagem
