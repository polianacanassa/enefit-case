"""QA funcional do PR-06: job do dia D, painel Streamlit e empacotamento Docker.

Sem rede. Os dados reais (data/extraido/, fora do Git) só são usados se existirem; senão, skip.
Saídas do job vão para um diretório temporário (nunca para resultados/).
"""
import importlib
import json
import os
import shutil
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[2]
DADOS = RAIZ / "data" / "extraido"
TEM_DADOS = (DADOS / "train.csv").is_file()
sem_dados = pytest.mark.skipif(not TEM_DADOS, reason="data/extraido/ ausente (dados nunca entram no Git)")
CHAVE = ["data", "hora", "condado", "is_business", "product_type", "is_consumption"]

for p in (RAIZ / "src", RAIZ / "scripts", RAIZ / "app"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import job  # noqa: E402
import dados_painel as dp  # noqa: E402
from validacao.formato import COLUNAS_SAIDA, validar_formato  # noqa: E402

st_testing = pytest.importorskip("streamlit.testing.v1")
AppTest = st_testing.AppTest
PAINEL = str(RAIZ / "app" / "painel.py")


# ---------------------------------------------------------------- dados sintéticos

def sintetico(dias=4, condados=(0, 1, 12), segmentos=((0, 1), (1, 3)), inicio="2022-06-01", seed=1, preco=100.0):
    rng = np.random.default_rng(seed)
    linhas = []
    for d in pd.date_range(inicio, periods=dias):
        for h in range(24):
            for c in condados:
                for b, p in segmentos:
                    for cons in (0, 1):
                        real = float(rng.uniform(10, 100))
                        linhas.append((d, h, c, b, p, cons, real + float(rng.uniform(-5, 5)), real))
    df = pd.DataFrame(linhas, columns=CHAVE + ["previsto_kwh", "real_kwh"])
    for c in ("hora", "condado", "is_business", "product_type", "is_consumption"):
        df[c] = df[c].astype("int8")
    df["erro_kwh"] = df["previsto_kwh"] - df["real_kwh"]
    df["preco_eur_mwh"] = float(preco)
    df["erro_eur"] = df["erro_kwh"].abs() * df["preco_eur_mwh"] / 1000
    df = df.sort_values(CHAVE, ignore_index=True)
    return df[COLUNAS_SAIDA]


def refaz_eur(df):
    df = df.copy()
    df["erro_kwh"] = df["previsto_kwh"] - df["real_kwh"]
    df["erro_eur"] = df["erro_kwh"].abs() * df["preco_eur_mwh"] / 1000
    return df


def painel(monkeypatch, pasta):
    monkeypatch.setenv("RESULTADOS_DIR", str(pasta))
    at = AppTest.from_file(PAINEL, default_timeout=120)
    at.run()
    return at


def metrica(at, inicio):
    return next(m for m in at.metric if m.label.startswith(inicio)).value


@pytest.fixture
def pasta(tmp_path):
    sintetico().to_parquet(tmp_path / "previsoes_baseline.parquet", index=False)
    return tmp_path


# ---------------------------------------------------------------- (a) job: execução real

@pytest.fixture(scope="module")
def job_real(tmp_path_factory):
    """Roda scripts/job.py de verdade, sobre data/extraido, com um 'modelo' falso carregado antes do job."""
    if not TEM_DADOS:
        pytest.skip("data/extraido/ ausente")
    base = tmp_path_factory.mktemp("job_real")
    fake = base / "fake"
    fake.mkdir()
    (fake / "modelo.py").write_text(textwrap.dedent("""
        import os, pandas as pd
        def treinar(dados_dir, ate):
            open(os.environ["QA_REGISTRO"], "w").write(f"{dados_dir}|{pd.Timestamp(ate).date()}")
            return "m"
        def prever(dia, m):
            df = pd.read_parquet(os.path.join(os.environ["RESULTADOS_DIR"], "previsoes_baseline.parquet"))
            return df[df["data"] == pd.Timestamp(dia)].reset_index(drop=True)
    """))
    res = base / "res"
    env = {**os.environ, "RESULTADOS_DIR": str(res), "PROCESSADO_DIR": str(base / "proc"),
           "DADOS_DIR": str(DADOS), "DIA_D": "2023-05-10", "QA_REGISTRO": str(base / "registro.txt"),
           "PYTHONPATH": f"{fake}{os.pathsep}{RAIZ / 'src'}"}
    # o job põe src/ na frente do sys.path: o falso precisa estar em sys.modules antes, senão roda o pacote real
    lancador = "import runpy, sys, modelo; runpy.run_path(sys.argv[1], run_name='__main__')"
    r = subprocess.run([sys.executable, "-c", lancador, str(RAIZ / "scripts" / "job.py")], env=env,
                       capture_output=True, text=True, cwd=base)
    return r, res, base


@sem_dados
def test_job_real_termina_e_nao_baixa_com_dados_presentes(job_real):
    r, _, _ = job_real
    assert r.returncode == 0, r.stderr[-2000:]
    assert "baixando" not in r.stdout
    assert "dados já presentes" in r.stdout


@sem_dados
def test_job_real_trata_antes_da_baseline_e_grava_processado(job_real):
    r, _, base = job_real
    assert r.stdout.index("tratamento") < r.stdout.index("linha de base")
    assert any((base / "proc").rglob("*")), "dados.pipeline não gravou nada em PROCESSADO_DIR"


@sem_dados
def test_job_real_baseline_no_formato_e_contagens_de_referencia(job_real):
    _, res, _ = job_real
    df = pd.read_parquet(res / "previsoes_baseline.parquet")
    validar_formato(df)
    assert list(df.columns) == COLUNAS_SAIDA
    ref = json.loads((RAIZ / "resultados" / "baseline_metricas.json").read_text())
    geral = ref["metricas"]["lag168h"]["geral"][0]
    assert len(df) == geral["n"] == 1362340
    assert df["preco_eur_mwh"].isna().sum() == geral["n_sem_preco"] == 2990
    assert df["erro_kwh"].abs().mean() == pytest.approx(geral["mae_kwh"], rel=1e-6)
    assert df["erro_eur"].sum() == pytest.approx(geral["erro_eur_total"], rel=1e-6)
    assert df["condado"].nunique() == 16 and 12 in set(df["condado"])


@sem_dados
def test_job_real_gancho_do_modelo_corte_d_menos_2(job_real):
    r, res, base = job_real
    dados, ate = (base / "registro.txt").read_text().split("|")
    assert ate == "2023-05-08"  # D = 2023-05-10 -> D-2
    assert Path(dados) == base / "proc"  # o modelo lê os Parquet tratados
    m = pd.read_parquet(res / "previsoes_modelo.parquet")
    validar_formato(m)
    assert set(m["data"]) == {pd.Timestamp("2023-05-10")}
    assert "treinando o modelo com alvo até 2023-05-08" in r.stdout


@sem_dados
def test_painel_com_a_baseline_real_bate_com_o_json(monkeypatch, tmp_path):
    ref = json.loads((RAIZ / "resultados" / "baseline_metricas.json").read_text())["metricas"]["lag168h"]["geral"][0]
    arq = RAIZ / "resultados" / "previsoes_baseline.parquet"
    if not arq.is_file():
        pytest.skip("resultados/previsoes_baseline.parquet ausente")
    shutil.copy(arq, tmp_path)  # só a linha de base: com o modelo na pasta, o painel abriria nele
    at = painel(monkeypatch, tmp_path)
    assert not at.exception
    assert metrica(at, "MAE") == f"{ref['mae_kwh']:,.2f}"
    assert metrica(at, "Erro em € (total)") == f"{ref['erro_eur_total']:,.0f}"
    assert metrica(at, "Erro em € (sem") == f"{ref['erro_eur_total_sem_pico']:,.0f}"
    assert metrica(at, "Linhas") == f"{ref['n']:,}"
    assert any("2.990" in c.value or "2,990" in c.value for c in at.caption)


# ---------------------------------------------------------------- (a)/(b) job: orquestração em processo

@pytest.fixture
def esqueleto(tmp_path, monkeypatch):
    """Job com baseline e tratamento trocados por registradores; devolve a lista de chamadas."""
    (tmp_path / "train.csv").write_text("x")
    chamadas = []
    monkeypatch.setenv("DADOS_DIR", str(tmp_path))
    monkeypatch.setenv("RESULTADOS_DIR", str(tmp_path / "res"))
    monkeypatch.setenv("PROCESSADO_DIR", str(tmp_path / "proc"))
    monkeypatch.delenv("DIA_D", raising=False)
    monkeypatch.setattr(job, "rodar_baseline", lambda d, s: chamadas.append("baseline"))
    monkeypatch.setattr(job, "tratar", lambda d, p: chamadas.append("tratar"))
    return chamadas, tmp_path


def instala_modelo(monkeypatch, previsoes=None, visto=None):
    mod = type(sys)("modelo")

    def treinar(dados_dir, ate):
        if visto is not None:
            visto["ate"] = ate
            visto["dados"] = dados_dir
        return "m"

    mod.treinar = treinar
    mod.prever = lambda dia, m: previsoes if previsoes is not None else sintetico(dias=1, inicio=str(pd.Timestamp(dia).date()))
    monkeypatch.setitem(sys.modules, "modelo", mod)
    orig = job.modulo_existe
    monkeypatch.setattr(job, "modulo_existe", lambda n: True if n == "modelo" else orig(n))


def test_job_sem_modelo_so_baseline_e_ordem_tratar_baseline(esqueleto, monkeypatch):
    chamadas, _ = esqueleto
    monkeypatch.setattr(job, "modulo_existe", lambda n: n == "dados")
    assert job.main() == 0
    assert chamadas == ["tratar", "baseline"]


def test_job_data_vazio_baixa_uma_vez(tmp_path, monkeypatch):
    baixadas = []
    monkeypatch.setenv("DADOS_DIR", str(tmp_path / "vazio"))
    monkeypatch.setenv("RESULTADOS_DIR", str(tmp_path / "res"))
    monkeypatch.setattr(job, "baixar", lambda d: baixadas.append(d))
    monkeypatch.setattr(job, "tratar", lambda d, p: None)
    monkeypatch.setattr(job, "rodar_baseline", lambda d, s: None)
    monkeypatch.setattr(job, "modulo_existe", lambda n: False)
    job.main()
    assert baixadas == [tmp_path / "vazio"]


def test_job_dados_so_com_pasta_vazia_ou_sem_train_conta_como_vazio(tmp_path):
    (tmp_path / "client.csv").write_text("x")
    assert not job.dados_presentes(tmp_path)  # documenta: o critério é train.csv, não "pasta vazia"


@pytest.mark.parametrize("dia,ate", [("2023-05-10", "2023-05-08"), ("2023-03-01", "2023-02-27"), ("2022-03-28", "2022-03-26")])
def test_modelo_recebe_ate_igual_a_d_menos_2_inclusive_na_troca_de_horario(esqueleto, monkeypatch, dia, ate):
    chamadas, _ = esqueleto
    visto = {}
    instala_modelo(monkeypatch, visto=visto)
    monkeypatch.setenv("DIA_D", dia)
    assert job.main() == 0
    assert pd.Timestamp(visto["ate"]) == pd.Timestamp(ate)


def test_modelo_fora_do_formato_nao_grava_e_nao_vira_traceback_silencioso(esqueleto, monkeypatch):
    _, tmp = esqueleto
    ruim = sintetico(dias=1).drop(columns=["erro_eur"])
    instala_modelo(monkeypatch, previsoes=ruim)
    monkeypatch.setenv("DIA_D", "2022-06-01")
    with pytest.raises(ValueError):
        job.main()
    assert not (tmp / "res" / "previsoes_modelo.parquet").exists()


def test_modelo_com_chave_duplicada_ou_hora_duplicada_e_rejeitado(esqueleto, monkeypatch):
    _, tmp = esqueleto
    d = sintetico(dias=1)
    dup = pd.concat([d, d[d["hora"] == 3]]).sort_values(CHAVE, ignore_index=True)  # dia de troca: hora 3 duplicada
    instala_modelo(monkeypatch, previsoes=dup)
    monkeypatch.setenv("DIA_D", "2022-06-01")
    with pytest.raises(ValueError, match="duplicada"):
        job.main()
    assert not (tmp / "res" / "previsoes_modelo.parquet").exists()


def test_modelo_com_erro_eur_inconsistente_e_rejeitado(esqueleto, monkeypatch):
    _, tmp = esqueleto
    d = sintetico(dias=1)
    d.loc[0, "erro_eur"] += 5
    instala_modelo(monkeypatch, previsoes=d)
    monkeypatch.setenv("DIA_D", "2022-06-01")
    with pytest.raises(ValueError):
        job.main()


def test_sem_dia_d_modelo_existente_nao_roda(esqueleto, monkeypatch):
    chamadas, tmp = esqueleto
    visto = {}
    instala_modelo(monkeypatch, visto=visto)
    assert job.main() == 0
    assert visto == {} and not (tmp / "res" / "previsoes_modelo.parquet").exists()


# ---------------------------------------------------------------- DIA_D: casos extremos

def test_dia_d_vazio_igual_a_ausente_modelo_nao_roda(esqueleto, monkeypatch, capsys):
    """O compose passa DIA_D="" quando a variável não existe."""
    visto = {}
    instala_modelo(monkeypatch, visto=visto)
    monkeypatch.setenv("DIA_D", "")
    assert job.main() == 0
    assert visto == {}
    assert "DIA_D não está definido" in capsys.readouterr().out


def test_dia_d_so_espacos(esqueleto, monkeypatch, capsys):
    """'   ' é truthy: cai em pd.Timestamp('   ') = NaT. O esperado é tratar como vazio ou erro claro."""
    instala_modelo(monkeypatch, visto={})
    monkeypatch.setenv("DIA_D", "   ")
    try:
        codigo = job.main()
    except Exception as e:  # traceback
        pytest.fail(f"DIA_D só com espaços estourou {type(e).__name__}: {e}")
    assert codigo in (0, 1)


def _achado(v, motivo):
    return pytest.param(v, marks=pytest.mark.xfail(strict=True, reason=f"ACHADO QA PR-06: {motivo}"))


@pytest.mark.parametrize("valor", [
    "ontem", "2023-13-45",
    _achado("today", "aceito; vira a data de hoje (D-2 de hoje) sem aviso"),
    _achado("NaT", "AttributeError com traceback (NaT.normalize)"),
    _achado("05/06/2023", "aceito como 6 de maio (formato americano) sem aviso"),
    _achado("20230605", "aceito, fora de AAAA-MM-DD"),
    _achado("2023-05-10 15:30", "aceito; hora descartada sem aviso"),
])
def test_dia_d_formato_invalido_ou_ambiguo_falha_com_mensagem_e_nao_roda_o_modelo(esqueleto, monkeypatch, capsys, valor):
    """README/docstring: DIA_D é AAAA-MM-DD e erros esperados saem como mensagem + código 1, sem traceback."""
    visto = {}
    instala_modelo(monkeypatch, visto=visto)
    monkeypatch.setenv("DIA_D", valor)
    try:
        codigo = job.main()
    except Exception as e:
        pytest.fail(f"DIA_D={valor!r}: traceback {type(e).__name__}: {str(e)[:80]} (esperado mensagem e código 1)")
    out = capsys.readouterr()
    assert codigo == 1 and "[job] ERRO" in out.err, f"DIA_D={valor!r} foi aceito (ate={visto.get('ate')})"
    assert visto == {}


# ---------------------------------------------------------------- (a) download e token

def test_baixar_rejeita_dados_dir_fora_do_padrao(tmp_path):
    with pytest.raises(job.ErroJob, match="grava sempre"):
        job.baixar(tmp_path / "outro")


def test_sem_token_mensagem_pede_kaggle_api_token_sem_traceback(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(job, "RAIZ", tmp_path)
    monkeypatch.delenv("KAGGLE_API_TOKEN", raising=False)
    monkeypatch.setattr(subprocess, "run", lambda cmd, check: (_ for _ in ()).throw(subprocess.CalledProcessError(1, cmd)))
    monkeypatch.setenv("DADOS_DIR", str(tmp_path / "data" / "extraido"))
    monkeypatch.setenv("RESULTADOS_DIR", str(tmp_path / "res"))
    assert job.main() == 1
    err = capsys.readouterr().err
    assert "KAGGLE_API_TOKEN" in err and "Traceback" not in err


def test_job_nao_vaza_o_token_na_saida(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(job, "RAIZ", tmp_path)
    monkeypatch.setenv("KAGGLE_API_TOKEN", "SEGREDO-QA-123")
    monkeypatch.setattr(subprocess, "run", lambda cmd, check: (_ for _ in ()).throw(subprocess.CalledProcessError(1, cmd)))
    monkeypatch.setenv("DADOS_DIR", str(tmp_path / "data" / "extraido"))
    monkeypatch.setenv("RESULTADOS_DIR", str(tmp_path / "res"))
    assert job.main() == 1
    o = capsys.readouterr()
    assert "SEGREDO-QA-123" not in o.out + o.err


# ---------------------------------------------------------------- (c) painel

def test_painel_sem_resultados_avisa(tmp_path, monkeypatch):
    at = painel(monkeypatch, tmp_path)
    assert not at.exception and any("Ainda não há" in i.value for i in at.info)


def test_painel_pasta_inexistente_avisa_sem_quebrar(tmp_path, monkeypatch):
    at = painel(monkeypatch, tmp_path / "nao_existe")
    assert not at.exception and any("Ainda não há" in i.value for i in at.info)


def test_painel_metricas_batem_com_calculo_independente(pasta, monkeypatch):
    df = pd.read_parquet(pasta / "previsoes_baseline.parquet")
    at = painel(monkeypatch, pasta)
    assert not at.exception
    assert metrica(at, "MAE") == f"{df['erro_kwh'].abs().mean():,.2f}"
    assert metrica(at, "Erro em € (total)") == f"{df['erro_eur'].sum():,.0f}"
    assert metrica(at, "Linhas") == f"{len(df):,}"
    assert len(at.get("vega_lite_chart")) == 1


def test_painel_filtro_condado(pasta, monkeypatch):
    df = pd.read_parquet(pasta / "previsoes_baseline.parquet")
    at = painel(monkeypatch, pasta)
    at.sidebar.multiselect[0].set_value([12]).run()
    sub = df[df["condado"] == 12]
    assert not at.exception
    assert metrica(at, "Linhas") == f"{len(sub):,}"
    assert metrica(at, "MAE") == f"{sub['erro_kwh'].abs().mean():,.2f}"


def test_painel_filtro_segmento(pasta, monkeypatch):
    df = pd.read_parquet(pasta / "previsoes_baseline.parquet")
    at = painel(monkeypatch, pasta)
    opcoes = at.sidebar.multiselect[1].options
    assert len(opcoes) == 2
    at.sidebar.multiselect[1].set_value([dp.rotulo_segmento(1, 3)]).run()
    sub = df[(df["is_business"] == 1) & (df["product_type"] == 3)]
    assert metrica(at, "Linhas") == f"{len(sub):,}"


@pytest.mark.parametrize("rotulo,valor", [("Consumo", 1), ("Produção", 0)])
def test_painel_filtro_consumo_producao(pasta, monkeypatch, rotulo, valor):
    df = pd.read_parquet(pasta / "previsoes_baseline.parquet")
    at = painel(monkeypatch, pasta)
    at.sidebar.radio[0].set_value(rotulo).run()
    sub = df[df["is_consumption"] == valor]
    assert metrica(at, "Linhas") == f"{len(sub):,}"
    assert metrica(at, "MAE") == f"{sub['erro_kwh'].abs().mean():,.2f}"


def test_painel_filtro_periodo(pasta, monkeypatch):
    df = pd.read_parquet(pasta / "previsoes_baseline.parquet")
    at = painel(monkeypatch, pasta)
    at.sidebar.date_input[0].set_value((pd.Timestamp("2022-06-02").date(), pd.Timestamp("2022-06-03").date())).run()
    sub = df[df["data"].between("2022-06-02", "2022-06-03")]
    assert not at.exception
    assert metrica(at, "Linhas") == f"{len(sub):,}"


def test_painel_periodo_com_uma_so_data_selecionada_nao_quebra(pasta, monkeypatch):
    at = painel(monkeypatch, pasta)
    at.sidebar.date_input[0].set_value((pd.Timestamp("2022-06-02").date(),)).run()
    assert not at.exception


def test_painel_filtro_sem_linhas_avisa(pasta, monkeypatch):
    at = painel(monkeypatch, pasta)
    at.sidebar.multiselect[0].set_value([]).run()
    assert not at.exception
    assert any("Nenhuma linha" in w.value for w in at.warning)
    assert len(at.metric) == 0


def test_painel_arquivo_corrompido_vira_aviso(tmp_path, monkeypatch):
    (tmp_path / "previsoes_baseline.parquet").write_bytes(b"isto nao e parquet")
    at = painel(monkeypatch, tmp_path)
    assert not at.exception
    assert any("Não consegui ler" in w.value for w in at.warning)


def test_painel_parquet_sem_colunas_do_formato_vira_aviso(tmp_path, monkeypatch):
    sintetico(dias=1).drop(columns=["erro_eur"]).to_parquet(tmp_path / "previsoes_baseline.parquet", index=False)
    at = painel(monkeypatch, tmp_path)
    assert not at.exception and any("Não consegui ler" in w.value for w in at.warning)


def test_painel_com_hora_de_pico_mostra_total_com_e_sem(pasta, monkeypatch):
    df = pd.read_parquet(pasta / "previsoes_baseline.parquet")
    pico = (df["data"] == df["data"].min()) & (df["hora"] == 18) & (df["condado"] == 0) & (df["is_consumption"] == 1) & (df["is_business"] == 0)
    df.loc[pico, "preco_eur_mwh"] = 4000.0
    df = refaz_eur(df)
    df.to_parquet(pasta / "previsoes_baseline.parquet", index=False)
    at = painel(monkeypatch, pasta)
    com = df["erro_eur"].sum()
    sem = df.loc[df["preco_eur_mwh"] < 4000, "erro_eur"].sum()
    assert metrica(at, "Erro em € (total)") == f"{com:,.0f}"
    assert metrica(at, "Erro em € (sem") == f"{sem:,.0f}"
    assert com > sem


def test_painel_precos_negativos_dao_custo_liquido(pasta, monkeypatch):
    df = pd.read_parquet(pasta / "previsoes_baseline.parquet")
    df.loc[df["hora"] == 4, "preco_eur_mwh"] = -500.0  # exagerado de propósito, para o sinal dominar
    df = refaz_eur(df)
    assert df["erro_eur"].sum() != df["erro_eur"].abs().sum()
    df.to_parquet(pasta / "previsoes_baseline.parquet", index=False)
    at = painel(monkeypatch, pasta)
    assert not at.exception
    assert metrica(at, "Erro em € (total)") == f"{df['erro_eur'].sum():,.0f}"
    assert any("custo líquido" in c.value for c in at.caption)


def test_painel_linhas_sem_preco_ficam_fora_do_euro_e_sao_contadas(pasta, monkeypatch):
    df = pd.read_parquet(pasta / "previsoes_baseline.parquet")
    ult = df["data"] == df["data"].max()
    df.loc[ult, ["preco_eur_mwh", "erro_eur"]] = np.nan
    df.to_parquet(pasta / "previsoes_baseline.parquet", index=False)
    at = painel(monkeypatch, pasta)
    assert not at.exception
    assert metrica(at, "Erro em € (total)") == f"{df['erro_eur'].sum():,.0f}"
    assert metrica(at, "MAE") == f"{df['erro_kwh'].abs().mean():,.2f}"  # MAE em kWh continua usando todas
    assert any(f"{int(ult.sum()):,}" in c.value and "sem preço" in c.value for c in at.caption)


def test_painel_todos_os_precos_nulos_nao_quebra(pasta, monkeypatch):
    df = pd.read_parquet(pasta / "previsoes_baseline.parquet")
    df[["preco_eur_mwh", "erro_eur"]] = np.nan
    df.to_parquet(pasta / "previsoes_baseline.parquet", index=False)
    at = painel(monkeypatch, pasta)
    assert not at.exception


def test_painel_segmento_sem_historico_aparece_so_nos_dias_novos(tmp_path, monkeypatch):
    a = sintetico(dias=4, segmentos=((0, 1),))
    b = sintetico(dias=2, segmentos=((1, 3),), inicio="2022-06-03", seed=5)  # segmento novo só nos 2 últimos dias
    df = pd.concat([a, b]).sort_values(CHAVE, ignore_index=True)
    df.to_parquet(tmp_path / "previsoes_baseline.parquet", index=False)
    at = painel(monkeypatch, tmp_path)
    assert not at.exception
    at.sidebar.multiselect[1].set_value([dp.rotulo_segmento(1, 3)]).run()
    sub = df[(df["is_business"] == 1)]
    assert metrica(at, "Linhas") == f"{len(sub):,}"
    at.sidebar.date_input[0].set_value((pd.Timestamp("2022-06-01").date(), pd.Timestamp("2022-06-02").date())).run()
    assert not at.exception and any("Nenhuma linha" in w.value for w in at.warning)


def test_painel_segmento_que_some_nao_quebra_o_periodo_posterior(tmp_path, monkeypatch):
    a = sintetico(dias=2, segmentos=((0, 1), (1, 3)))
    b = sintetico(dias=2, segmentos=((0, 1),), inicio="2022-06-03", seed=7)
    df = pd.concat([a, b]).sort_values(CHAVE, ignore_index=True)
    df.to_parquet(tmp_path / "previsoes_baseline.parquet", index=False)
    at = painel(monkeypatch, tmp_path)
    at.sidebar.date_input[0].set_value((pd.Timestamp("2022-06-03").date(), pd.Timestamp("2022-06-04").date())).run()
    assert not at.exception
    sub = df[df["data"] >= "2022-06-03"]
    assert metrica(at, "Linhas") == f"{len(sub):,}"


def test_painel_dia_de_troca_de_horario_sem_hora_3_nao_quebra_e_nao_inventa_linha(tmp_path, monkeypatch):
    df = sintetico(dias=3, inicio="2022-10-29")
    df = df[~((df["data"] == "2022-10-30") & (df["hora"] == 3))].reset_index(drop=True)  # H02: hora-fonte descartada
    df.to_parquet(tmp_path / "previsoes_baseline.parquet", index=False)
    at = painel(monkeypatch, tmp_path)
    assert not at.exception
    assert metrica(at, "Linhas") == f"{len(df):,}"
    serie = dp.serie_previsto_real(df)
    assert pd.Timestamp("2022-10-30 03:00") not in serie.index


def test_painel_hora_duplicada_no_parquet_e_contada_sem_quebrar(tmp_path, monkeypatch):
    """O painel não valida chave única (só o job valida). Documenta o comportamento."""
    df = sintetico(dias=2)
    dup = pd.concat([df, df[df["hora"] == 3]]).sort_values(CHAVE, ignore_index=True)
    dup.to_parquet(tmp_path / "previsoes_baseline.parquet", index=False)
    at = painel(monkeypatch, tmp_path)
    assert not at.exception
    assert metrica(at, "Linhas") == f"{len(dup):,}"


def test_painel_condado_12_aparece_como_opcao(pasta, monkeypatch):
    at = painel(monkeypatch, pasta)
    assert "12" in [str(o) for o in at.sidebar.multiselect[0].options]


def test_painel_comparacao_modelo_x_baseline_nas_linhas_em_comum(pasta, monkeypatch):
    base = pd.read_parquet(pasta / "previsoes_baseline.parquet")
    mod = sintetico(dias=2, seed=9)  # cobre menos dias que a baseline
    mod.to_parquet(pasta / "previsoes_modelo.parquet", index=False)
    at = painel(monkeypatch, pasta)
    assert not at.exception
    assert len(at.dataframe) == 1
    tab = at.dataframe[0].value
    assert set(tab.index) == {"baseline", "modelo"}
    n_comum = len(mod)  # os 2 primeiros dias estão nas duas fontes
    assert int(tab.loc["baseline", "n"]) == int(tab.loc["modelo", "n"]) == n_comum
    comuns = base[base["data"] <= mod["data"].max()]
    assert float(tab.loc["baseline", "mae_kwh"]) == pytest.approx(comuns["erro_kwh"].abs().mean())


def test_painel_seleciona_modelo_por_padrao_quando_existe(pasta, monkeypatch):
    sintetico(seed=3).to_parquet(pasta / "previsoes_modelo.parquet", index=False)
    at = painel(monkeypatch, pasta)
    assert at.sidebar.selectbox[0].value == "modelo"


def test_painel_so_baseline_nao_mostra_comparacao(pasta, monkeypatch):
    at = painel(monkeypatch, pasta)
    assert len(at.dataframe) == 0


def test_painel_nao_escreve_em_resultados(pasta, monkeypatch):
    antes = {p.name: p.stat().st_mtime_ns for p in pasta.iterdir()}
    painel(monkeypatch, pasta)
    assert {p.name: p.stat().st_mtime_ns for p in pasta.iterdir()} == antes


def test_dados_painel_filtrar_none_nao_filtra_e_vazio_devolve_none():
    df = sintetico(dias=1)
    assert len(dp.filtrar(df)) == len(df)
    m = dp.metricas(df.iloc[0:0])
    assert m["n"] == 0 and m["mae_kwh"] is None


# ---------------------------------------------------------------- (d) empacotamento

def tracked():
    out = subprocess.run(["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True, check=True).stdout.split("\n")
    return [f for f in out if f]


def test_nenhum_segredo_literal_no_repositorio():
    padroes = [r"KGAT_[0-9a-f]{16,}", r"(?i)kaggle_api_token\s*[=:]\s*['\"]?[A-Za-z0-9_\-]{16,}",
               r"(?i)postgres(ql)?://[^\s:]+:[^\s@]+@", r"AKIA[0-9A-Z]{16}", r"(?i)\"key\"\s*:\s*\"[0-9a-f]{32}\""]
    achados = []
    for f in tracked():
        p = RAIZ / f
        if not p.is_file() or p.stat().st_size > 2_000_000 or p.suffix in {".parquet", ".png", ".pdf"}:
            continue
        try:
            t = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for pad in padroes:
            if re.search(pad, t):
                achados.append((f, pad))
    assert not achados, achados


def test_env_nao_versionado_e_env_example_sem_valor():
    arquivos = tracked()
    assert ".env" not in arquivos
    ex = (RAIZ / ".env.example").read_text()
    assert re.search(r"(?m)^KAGGLE_API_TOKEN=\s*$", ex)
    assert not any(f.startswith(("data/", "data\\")) for f in arquivos)
    assert not any(f.endswith((".csv", ".parquet", ".zip")) and not f.startswith("agentes/registro/") for f in arquivos)


def test_dockerfile_usuario_nao_root_sem_copy_amplo_sem_env_de_segredo():
    d = (RAIZ / "Dockerfile").read_text()
    uid = re.search(r"useradd[^\n]*--uid (\d+)", d)
    assert uid and int(uid.group(1)) > 0
    assert re.search(r"(?m)^USER app\s*$", d)
    assert d.index("USER app") > d.index("pip install")
    assert not re.search(r"(?m)^COPY\s+\.\s", d)
    assert not re.search(r"(?im)^\s*(ENV|ARG)[^\n]*(TOKEN|SECRET|PASSWORD)", d)


def test_dockerignore_exclui_o_essencial():
    linhas = {l.strip() for l in (RAIZ / ".dockerignore").read_text().splitlines()}
    for x in (".git", ".env", ".env.*", "data", "resultados", "*.csv", "*.parquet", "*.zip", "tests", "agentes"):
        assert x in linhas, x


def test_compose_painel_ro_porta_local_pull_never_e_sem_token_literal():
    yaml = pytest.importorskip("yaml")
    c = yaml.safe_load((RAIZ / "docker-compose.yml").read_text())
    p, j = c["services"]["painel"], c["services"]["job"]
    assert p["pull_policy"] == "never"
    assert p["ports"] == ["127.0.0.1:8501:8501"]
    assert any(v.endswith(":ro") and "resultados" in v for v in p["volumes"])
    assert not any("dados" in v.split(":")[0] for v in p["volumes"]), "painel não precisa dos dados brutos"
    assert j["environment"]["KAGGLE_API_TOKEN"] == "${KAGGLE_API_TOKEN:-}"
    assert "env_file" not in j and "env_file" not in p
    assert "privileged" not in j and "privileged" not in p
    assert "user" not in j or str(j["user"]) not in ("0", "root")


def test_compose_job_tem_dia_d_vazio_por_padrao_coerente_com_o_job():
    yaml = pytest.importorskip("yaml")
    c = yaml.safe_load((RAIZ / "docker-compose.yml").read_text())
    assert c["services"]["job"]["environment"]["DIA_D"] == "${DIA_D:-}"


def test_requirements_cobre_o_que_o_container_importa():
    req = (RAIZ / "requirements.txt").read_text().lower()
    for pkg in ("streamlit", "pandas", "pyarrow", "numpy"):
        assert pkg in req, pkg


def test_readme_documenta_os_comandos_que_existem():
    r = (RAIZ / "README.md").read_text()
    for t in ("docker compose up", ".env.example", "KAGGLE_API_TOKEN", "DIA_D", "127.0.0.1", "8501"):
        assert t in r, t
    assert (RAIZ / ".env.example").is_file()
    assert "docker compose down -v" in r


def test_readme_dia_d_com_data_ambigua_descrito():
    """O README/docstring dizem AAAA-MM-DD; o job precisa recusar o que não é isso (ver testes de DIA_D)."""
    assert "AAAA-MM-DD" in (RAIZ / "scripts" / "job.py").read_text()
