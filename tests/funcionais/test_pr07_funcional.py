"""QA funcional do PR-07: o job do dia D roda o pacote `modelo` real e o painel mostra `baseline` e `modelo`.

Um teste (ou mais) por critério de aceite de `agentes/registro/PR-07/tarefa.md` e os casos extremos de dados. Os
testes com dados reais usam `data/extraido/` (fora do Git) e são pulados sem ele. Todas as saídas vão para pasta
temporária, nunca para `resultados/`.

Os casos extremos sobre dados reais chamam `treinar_de_bases` e `prever` com poucas árvores: conferem linhas, chaves
e nulos, não a qualidade da previsão. A construção da imagem Docker e a espera do painel pelo job em execução não são
cobertas aqui (sem daemon).
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from validacao.formato import COLUNAS_SAIDA, validar_formato

RAIZ = Path(__file__).resolve().parents[2]
DADOS = RAIZ / "data" / "extraido"
sem_dados = pytest.mark.skipif(not (DADOS / "train.csv").is_file(), reason="data/extraido/ ausente")
BASE_ANTES_DO_PR = "bd92b0b37eb56d2470c915d86ce5725a10f38522"  # origin/main antes do PR-07
SEG = ["county", "is_business", "product_type"]
CHAVE = ["data", "hora", "condado", "is_business", "product_type", "is_consumption"]
D = pd.Timestamp("2023-05-30")

for p in (RAIZ / "src", RAIZ / "scripts", RAIZ / "app"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import job  # noqa: E402
import dados_painel as dp  # noqa: E402

AppTest = pytest.importorskip("streamlit.testing.v1").AppTest
PAINEL = str(RAIZ / "app" / "painel.py")


def _carregar_por_caminho(nome: str, caminho: Path):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sinteticas = _carregar_por_caminho("qa07_conftest_modelo", RAIZ / "tests" / "modelo" / "conftest.py")
real_do_pr = _carregar_por_caminho("qa07_job_pacote_real", RAIZ / "tests" / "modelo" / "test_job_pacote_real.py")


def ambiente(**extra) -> dict:
    fora = ("DIA_D", "DADOS_DIR", "PROCESSADO_DIR", "RESULTADOS_DIR", "PYTHONPATH", "KAGGLE_API_TOKEN")
    return {**{k: v for k, v in os.environ.items() if k not in fora}, **extra}


# ---------------------------------------------------------------- job real, num layout igual ao da imagem

@pytest.fixture(scope="module")
def imagem(tmp_path_factory) -> Path:
    """Só o que o Dockerfile copia (src, app, scripts), para o job não depender de nada excluído da imagem."""
    if not (DADOS / "train.csv").is_file():
        pytest.skip("data/extraido/ ausente")
    pasta = tmp_path_factory.mktemp("imagem")
    for nome in ("src", "app", "scripts"):
        shutil.copytree(RAIZ / nome, pasta / nome, ignore=shutil.ignore_patterns("__pycache__"))
    return pasta


def rodar_job(imagem: Path, base: Path, dia: str):
    env = ambiente(PYTHONPATH=str(imagem / "src"), DADOS_DIR=str(DADOS), PROCESSADO_DIR=str(base / "proc"),
                   RESULTADOS_DIR=str(base / "res"), DIA_D=dia)
    return subprocess.run([sys.executable, str(imagem / "scripts" / "job.py")], env=env, cwd=imagem,
                          capture_output=True, text=True, timeout=900)


@pytest.fixture(scope="module")
def rodada(imagem, tmp_path_factory):
    base = tmp_path_factory.mktemp("com_dia_d")
    return rodar_job(imagem, base, str(D.date())), base / "res", base / "proc"


@pytest.fixture(scope="module")
def modelo_job(rodada) -> pd.DataFrame:
    r, res, _ = rodada
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
    return pd.read_parquet(res / "previsoes_modelo.parquet")


@pytest.fixture(scope="module")
def treino_cru() -> pd.DataFrame:
    if not (DADOS / "train.csv").is_file():
        pytest.skip("data/extraido/ ausente")
    t = pd.read_csv(DADOS / "train.csv", usecols=SEG + ["is_consumption", "datetime", "target"],
                    parse_dates=["datetime"])
    return t[t["datetime"] >= "2022-10-01"]


# ---------------------------------------------------------------- critério 1: código 0, formato, só o dia D

@sem_dados
def test_c1_job_real_termina_com_zero_e_grava_so_o_dia_d_no_formato(rodada, modelo_job):
    r, res, _ = rodada
    assert r.returncode == 0 and "Traceback" not in r.stderr
    assert sorted(p.name for p in res.glob("*.parquet")) == ["previsoes_baseline.parquet", "previsoes_modelo.parquet"]
    assert list(modelo_job.columns) == COLUNAS_SAIDA
    validar_formato(modelo_job)
    assert set(modelo_job["data"]) == {D}
    assert sorted(modelo_job["hora"].unique()) == list(range(24))
    assert (modelo_job["previsto_kwh"] >= 0).all() and np.isfinite(modelo_job["previsto_kwh"]).all()


@sem_dados
def test_c1_linhas_reais_e_precos_batem_com_os_csv(modelo_job, treino_cru):
    foto = pd.read_csv(DADOS / "client.csv", parse_dates=["date"])
    segmentos = foto.loc[foto["date"] == D - pd.Timedelta(days=2), SEG].drop_duplicates()
    assert len(modelo_job) == len(segmentos) * 2 * 24 == 3120

    alvo = treino_cru[treino_cru["datetime"].dt.normalize() == D]
    assert len(modelo_job) == len(alvo)
    assert modelo_job["real_kwh"].sum() == pytest.approx(alvo["target"].sum())
    assert modelo_job.groupby("is_consumption")["real_kwh"].sum().to_dict() == pytest.approx(
        alvo.groupby("is_consumption")["target"].sum().to_dict())

    precos = pd.read_csv(DADOS / "electricity_prices.csv", parse_dates=["forecast_date"])
    precos["local"] = precos["forecast_date"] + pd.Timedelta(hours=1)  # alinhamento da H27
    do_dia = precos[precos["local"].dt.normalize() == D]
    esperado = do_dia.set_index(do_dia["local"].dt.hour)["euros_per_mwh"]
    obtido = modelo_job.groupby("hora")["preco_eur_mwh"].first()
    assert obtido.to_numpy() == pytest.approx(esperado.loc[obtido.index].to_numpy())
    assert modelo_job["erro_eur"].to_numpy() == pytest.approx(
        (modelo_job["erro_kwh"].abs() * modelo_job["preco_eur_mwh"] / 1000).to_numpy())


@sem_dados
def test_c1_modelo_cobre_as_mesmas_linhas_e_o_mesmo_real_da_linha_de_base(rodada, modelo_job):
    base = pd.read_parquet(rodada[1] / "previsoes_baseline.parquet")
    b = base[base["data"] == D]
    j = modelo_job.merge(b, on=CHAVE, suffixes=("_m", "_b"), validate="1:1")
    assert len(j) == len(modelo_job)
    assert j["real_kwh_m"].to_numpy() == pytest.approx(j["real_kwh_b"].to_numpy())


# ---------------------------------------------------------------- critério 2: corte em D-2, calculado pelo job

def rodar_job_sintetico(tmp_path, monkeypatch, bases, dia: str) -> tuple[int, Path]:
    """`job.main()` com o pacote `modelo` real sobre bases sintéticas; tratamento e linha de base trocados."""
    bruto, proc, saida = tmp_path / "bruto", tmp_path / "proc", tmp_path / "res"
    bruto.mkdir(exist_ok=True)
    (bruto / "train.csv").write_text("x")
    for k, v in {"DADOS_DIR": bruto, "PROCESSADO_DIR": proc, "RESULTADOS_DIR": saida}.items():
        monkeypatch.setenv(k, str(v))
    monkeypatch.setenv("DIA_D", dia)
    monkeypatch.setattr(job, "tratar", lambda e, p: real_do_pr.gravar_como_o_pipeline(bases, p))
    monkeypatch.setattr(job, "rodar_baseline", lambda e, s: None)
    return job.main(), saida


@pytest.mark.parametrize("dia,ate", [("2022-04-08", "2022-04-06"), ("2022-03-29", "2022-03-27")])
def test_c2_job_calcula_o_corte_d_menos_2_e_o_treino_nao_passa_dele(tmp_path, monkeypatch, dia, ate):
    import modelo

    visto = {}
    treinar = modelo.treinar

    def espia(pasta, corte, **kw):
        m = treinar(pasta, corte, n_arvores=5)
        visto.update(pasta=Path(pasta), ate=pd.Timestamp(corte), ultimo=m.ultimo_dia_treino)
        return m

    monkeypatch.setattr(modelo, "treinar", espia)
    codigo, _ = rodar_job_sintetico(tmp_path, monkeypatch, sinteticas.construir_bases(), dia)
    assert codigo == 0
    assert visto["ate"] == visto["ultimo"] == pd.Timestamp(ate)
    assert visto["pasta"] == tmp_path / "proc"


@sem_dados
def test_c2_envenenar_o_futuro_nao_muda_a_previsao_do_job(rodada, modelo_job, tmp_path):
    """Treino completo de novo sobre os Parquet do job, com tudo o que não existia às 11h de D-1 adulterado."""
    import modelo

    proc = tmp_path / "proc"
    shutil.copytree(rodada[2], proc)

    def adulterar(nome, mascara, colunas):
        t = pd.read_parquet(proc / f"{nome}.parquet")
        m = mascara(t)
        assert m.any(), nome
        for c in colunas:
            t.loc[m, c] = 1e6
        t.to_parquet(proc / f"{nome}.parquet", index=False)

    adulterar("alvo", lambda t: t["datetime"] >= D - pd.Timedelta(days=1), ["target"])
    adulterar("cliente", lambda t: t["date"] > D - pd.Timedelta(days=2), ["installed_capacity", "eic_count"])
    adulterar("historico_condado", lambda t: t["datetime"] >= D - pd.Timedelta(days=1) + pd.Timedelta(hours=11),
              ["temperature", "shortwave_radiation", "cloudcover_total"])
    adulterar("previsao_condado", lambda t: t["origin_datetime"] >= D, ["temperature"])
    adulterar("precos", lambda t: t["datetime_local"].notna(), ["euros_per_mwh"])

    m = modelo.treinar(str(proc), D - pd.Timedelta(days=2))
    obtido = modelo.prever(D, m)
    np.testing.assert_array_equal(obtido["previsto_kwh"].to_numpy(), modelo_job["previsto_kwh"].to_numpy())


# ---------------------------------------------------------------- critério 3: painel com baseline e modelo

def abrir_painel(monkeypatch, pasta):
    monkeypatch.setenv("RESULTADOS_DIR", str(pasta))
    at = AppTest.from_file(PAINEL, default_timeout=300)
    at.run()
    assert not at.exception, at.exception
    return at


def valor(at, inicio):
    return next(m for m in at.metric if m.label.startswith(inicio)).value


@sem_dados
def test_c3_painel_lista_as_duas_fontes_com_modelo_selecionado(rodada, modelo_job, monkeypatch):
    res = rodada[1]
    at = abrir_painel(monkeypatch, res)
    fonte = at.sidebar.selectbox[0]
    assert list(fonte.options) == ["baseline", "modelo"] and fonte.value == "modelo"
    assert valor(at, "Linhas") == f"{len(modelo_job):,}"
    assert valor(at, "MAE") == f"{modelo_job['erro_kwh'].abs().mean():,.2f}"
    assert valor(at, "Erro em € (total)") == f"{modelo_job['erro_eur'].sum():,.0f}"
    tabela = at.dataframe[0].value
    assert list(tabela.index) == ["baseline", "modelo"]
    assert list(tabela["n"]) == [3120, 3120]  # nas linhas em comum


@sem_dados
def test_c3_filtros_de_condado_tipo_e_periodo_com_a_fonte_modelo(rodada, modelo_job, monkeypatch):
    at = abrir_painel(monkeypatch, rodada[1])
    at.sidebar.multiselect[0].set_value([12]).run()
    at.sidebar.radio[0].set_value("Produção").run()
    sel = modelo_job[(modelo_job["condado"] == 12) & (modelo_job["is_consumption"] == 0)]
    assert len(sel) and valor(at, "Linhas") == f"{len(sel):,}"
    assert valor(at, "MAE") == f"{sel['erro_kwh'].abs().mean():,.2f}"

    at.sidebar.selectbox[0].set_value("baseline").run()
    assert not at.exception and at.metric


@sem_dados
def test_c3_periodo_padrao_segue_a_fonte_escolhida(rodada, modelo_job, monkeypatch):
    at = abrir_painel(monkeypatch, rodada[1])
    assert tuple(at.sidebar.date_input[0].value) == (D.date(), D.date())
    assert any("cobre de 30/05/2023 a 30/05/2023" in c.value for c in at.sidebar.caption)
    at.sidebar.selectbox[0].set_value("baseline").run()
    assert not at.exception
    assert tuple(at.sidebar.date_input[0].value) == (pd.Timestamp("2022-04-01").date(), pd.Timestamp("2023-05-31").date())


# ---------------------------------------------------------------- critério 4: o teste real falha no código antigo

def rodar_teste_do_pr(pasta: Path):
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/modelo/test_job_pacote_real.py"],
        cwd=pasta, env=ambiente(), capture_output=True, text=True, timeout=900)


def test_c4_teste_com_pacote_real_falha_no_codigo_anterior_ao_pr(tmp_path):
    pacote = subprocess.run(["git", "archive", BASE_ANTES_DO_PR, "src", "scripts", "tests/modelo", "pytest.ini"],
                            cwd=RAIZ, capture_output=True)
    if pacote.returncode != 0:
        pytest.skip("commit anterior ao PR não está neste clone")
    subprocess.run(["tar", "-x", "-C", str(tmp_path)], input=pacote.stdout, check=True)
    shutil.copy(RAIZ / "tests" / "modelo" / "test_job_pacote_real.py", tmp_path / "tests" / "modelo")
    r = rodar_teste_do_pr(tmp_path)
    assert r.returncode == 1, r.stdout[-3000:]
    assert "2 failed" in r.stdout and "has no attribute 'treinar'" in r.stdout


@pytest.mark.parametrize("arquivo,de,para", [
    ("src/modelo/__init__.py", "from .modelo import periodo_previsivel, prever, treinar", ""),
    ("scripts/job.py", "rodar_modelo(processado, saida", "rodar_modelo(dados_dir, saida"),
    ("scripts/job.py", "modelo.prever(d, treinado)", "modelo.prever(treinado, d)"),
], ids=["sem-exports", "pasta-bruta", "argumentos-trocados"])
def test_c4_cada_falha_do_diagnostico_derruba_o_teste_sozinha(tmp_path, arquivo, de, para):
    for nome in ("src", "scripts", "tests/modelo"):
        shutil.copytree(RAIZ / nome, tmp_path / nome, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(RAIZ / "pytest.ini", tmp_path)
    alvo = tmp_path / arquivo
    texto = alvo.read_text()
    assert texto.count(de) == 1
    alvo.write_text(texto.replace(de, para))
    r = rodar_teste_do_pr(tmp_path)
    assert r.returncode == 1 and "2 failed" in r.stdout, r.stdout[-3000:]


# ---------------------------------------------------------------- critério 5: painel só depois do job com sucesso

def test_c5_compose_interpretado_leva_dia_d_ao_job_e_exige_sucesso(tmp_path):
    if not shutil.which("docker"):
        pytest.skip("docker ausente")
    shutil.copy(RAIZ / "docker-compose.yml", tmp_path)  # sem o .env local
    r = subprocess.run(["docker", "compose", "config", "--format", "json"], cwd=tmp_path,
                       env=ambiente(DIA_D="2023-05-30"), capture_output=True, text=True)
    if r.returncode != 0 and "not a docker command" in r.stderr:
        pytest.skip("docker compose ausente")
    assert r.returncode == 0, r.stderr
    s = json.loads(r.stdout)["services"]
    assert s["job"]["environment"]["DIA_D"] == "2023-05-30"
    assert s["painel"]["depends_on"]["job"]["condition"] == "service_completed_successfully"
    assert s["job"]["restart"] == "no"


def test_c5_dia_d_invalido_sai_com_codigo_1(tmp_path, monkeypatch, capsys):
    codigo, saida = rodar_job_sintetico(tmp_path, monkeypatch, sinteticas.construir_bases(), "amanha")
    assert codigo == 1 and "DIA_D inválido" in capsys.readouterr().err
    assert not (saida / "previsoes_modelo.parquet").exists()


@pytest.mark.parametrize("dia", ["2022-03-02", "2022-05-01"])  # antes do primeiro e depois do último dia possível
def test_c5_dia_fora_dos_dados_falha_sem_gravar_o_modelo(tmp_path, monkeypatch, capsys, dia):
    codigo, saida = rodar_job_sintetico(tmp_path, monkeypatch, sinteticas.construir_bases(), dia)
    assert codigo == 1 and "fora do período dos dados" in capsys.readouterr().err
    assert not (saida / "previsoes_modelo.parquet").exists()


# ---------------------------------------------------------------- critério 6: sem DIA_D, só a linha de base

@sem_dados
def test_c6_sem_dia_d_grava_so_a_linha_de_base_igual(imagem, rodada, tmp_path, monkeypatch):
    r = rodar_job(imagem, tmp_path, "")  # o compose passa DIA_D vazio quando não definido
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
    res = tmp_path / "res"
    assert [p.name for p in res.glob("*.parquet")] == ["previsoes_baseline.parquet"]
    assert "DIA_D não está definido" in r.stdout and "treinando" not in r.stdout
    pd.testing.assert_frame_equal(pd.read_parquet(res / "previsoes_baseline.parquet"),
                                  pd.read_parquet(rodada[1] / "previsoes_baseline.parquet"))
    at = abrir_painel(monkeypatch, res)
    assert list(at.sidebar.selectbox[0].options) == ["baseline"] and not at.dataframe


def test_c6_rodar_sem_dia_d_apaga_a_previsao_de_uma_rodada_anterior(tmp_path, monkeypatch):
    """No volume `resultados`, o modelo de ontem não pode continuar no painel."""
    bases = sinteticas.construir_bases()
    codigo, saida = rodar_job_sintetico(tmp_path, monkeypatch, bases, "2022-04-08")
    assert codigo == 0
    codigo, saida = rodar_job_sintetico(tmp_path, monkeypatch, bases, "")
    assert codigo == 0
    assert list(dp.listar_fontes(saida)) == []  # neste teste a linha de base é uma função vazia


# ---------------------------------------------------------------- casos extremos: dados reais

@pytest.fixture(scope="module")
def bases_reais(rodada):
    from modelo import leitura

    assert rodada[0].returncode == 0
    return leitura.carregar(rodada[2])


@pytest.fixture(scope="module")
def prever_rapido(bases_reais):
    """`prever(D)` sobre os dados reais com um modelo de 5 árvores treinado até D-2."""
    from modelo.modelo import prever, treinar_de_bases

    feitos: dict = {}

    def _prever(dia: str, bases=None):
        d = pd.Timestamp(dia)
        if d not in feitos:
            feitos[d] = treinar_de_bases(bases_reais, d - pd.Timedelta(days=2), n_arvores=5)
        s = prever(d, feitos[d], bases)
        validar_formato(s)
        return s

    return _prever


def segmentos(df, county="condado") -> set:
    return set(map(tuple, df[[county, "is_business", "product_type"]].astype(int).values.tolist()))


@sem_dados
@pytest.mark.parametrize("dia,linhas", [("2023-03-26", 3036), ("2022-10-30", 3128)], ids=["primavera", "outono"])
def test_dia_de_troca_de_horario_sem_hora_3_e_sem_duplicata(prever_rapido, treino_cru, dia, linhas):
    s = prever_rapido(dia)
    cru = treino_cru[treino_cru["datetime"].dt.normalize() == pd.Timestamp(dia)]
    alvo = cru.dropna(subset=["target"])  # as 03h do dia de troca vêm sem alvo no train.csv (H02)
    assert set(cru.loc[cru["target"].isna(), "datetime"].dt.hour) == {3}
    assert 3 not in set(s["hora"]) and s["hora"].nunique() == 23
    assert not s.duplicated(CHAVE).any()
    assert len(s) == len(alvo) == linhas
    assert s["real_kwh"].notna().all()
    assert s["real_kwh"].sum() == pytest.approx(alvo["target"].sum())


@sem_dados
def test_segmento_que_some_nao_e_previsto(modelo_job, bases_reais):
    sumido = (7, 0, 2)  # último alvo e última foto em março de 2023
    assert sumido in segmentos(bases_reais["alvo"], "county")
    assert sumido not in segmentos(modelo_job)


@sem_dados
def test_segmento_na_foto_sem_alvo_no_dia_sai_com_real_nulo(prever_rapido):
    s = prever_rapido("2023-05-28")
    nulos = s[s["real_kwh"].isna()]
    assert segmentos(nulos) == {(11, 0, 2)} and len(nulos) == 48
    assert nulos["erro_eur"].isna().all() and nulos["preco_eur_mwh"].notna().all()
    assert np.isfinite(nulos["previsto_kwh"]).all()


@sem_dados
def test_legenda_do_painel_nao_chama_de_sem_preco_linha_que_tem_preco(prever_rapido, tmp_path, monkeypatch):
    s = prever_rapido("2023-05-28")
    s.to_parquet(tmp_path / "previsoes_modelo.parquet", index=False)
    at = abrir_painel(monkeypatch, tmp_path)
    sem_preco = int(s["preco_eur_mwh"].isna().sum())  # 0 neste dia
    legendas = [c.value for c in at.caption if "sem preço" in c.value]
    assert bool(legendas) == bool(sem_preco), legendas


@sem_dados
def test_segmento_que_aparece_com_um_dia_de_historico_e_previsto(prever_rapido, bases_reais):
    novo = (14, 1, 2)  # primeira foto e primeiro alvo em 2022-11-01
    assert novo not in segmentos(prever_rapido("2022-11-02"))  # sem foto em D-2
    s = prever_rapido("2022-11-03")
    linhas = s[(s["condado"] == 14) & (s["is_business"] == 1) & (s["product_type"] == 2)]
    assert len(linhas) == 48 and np.isfinite(linhas["previsto_kwh"]).all()


def test_segmento_sem_nenhum_historico_e_previsto_se_estiver_na_foto_de_d_menos_2():
    from modelo.modelo import prever, treinar_de_bases

    bases = sinteticas.construir_bases()
    dia = pd.Timestamp("2022-04-08")
    nova = {"county": 1, "is_business": 0, "product_type": 2, "date": dia - pd.Timedelta(days=2),
            "installed_capacity": 50.0, "eic_count": 5}
    bases["cliente"] = pd.concat([bases["cliente"], pd.DataFrame([nova])], ignore_index=True)
    s = prever(dia, treinar_de_bases(bases, dia - pd.Timedelta(days=2), n_arvores=5))
    validar_formato(s)
    linhas = s[(s["condado"] == 1) & (s["is_business"] == 0) & (s["product_type"] == 2)]
    assert len(linhas) == 48 and np.isfinite(linhas["previsto_kwh"]).all() and linhas["real_kwh"].isna().all()


@sem_dados
def test_condado_12_sem_estacao_recebe_clima_e_e_previsto(modelo_job, bases_reais):
    from modelo import atributos
    from modelo.modelo import grade_do_dia

    c12 = modelo_job[modelo_job["condado"] == 12]
    assert len(c12) >= 48 and np.isfinite(c12["previsto_kwh"]).all()
    grade = grade_do_dia(bases_reais, D)
    X = atributos.montar_atributos(bases_reais, grade[grade["county"] == 12])
    assert X["prev_temperature"].notna().all() and X["hist_temperature_lag48h"].notna().all()


@sem_dados
@pytest.mark.parametrize("condados", [[0], list(range(16))], ids=["um-condado", "rodada-inteira"])
def test_previsao_do_tempo_ausente_nao_derruba_a_previsao(prever_rapido, bases_reais, condados):
    """Sai previsão para todas as linhas (o LightGBM trata o nulo), com aviso."""
    p = bases_reais["previsao"]
    falta = p["county"].isin(condados) & (p["forecast_datetime"].dt.normalize() == D)
    assert falta.any()
    with pytest.warns(UserWarning, match="sem previsão do tempo"):
        s = prever_rapido(str(D.date()), {**bases_reais, "previsao": p[~falta]})
    assert len(s) == 3120 and np.isfinite(s["previsto_kwh"]).all()


@sem_dados
def test_primeiros_dias_dos_dados(bases_reais):
    from modelo.modelo import prever, treinar_de_bases

    with pytest.raises(ValueError, match="sem alvo para treinar"):
        treinar_de_bases(bases_reais, "2021-09-01", n_arvores=5)  # D = 2021-09-03
    m = treinar_de_bases(bases_reais, "2021-09-02", n_arvores=5)  # D = 2021-09-04, primeiro dia possível
    s = prever("2021-09-04", m)
    validar_formato(s)
    assert len(s) and np.isfinite(s["previsto_kwh"]).all()


@sem_dados
def test_pico_de_4000_euros_entra_no_total_e_sai_do_total_sem_pico(prever_rapido):
    s = prever_rapido("2022-08-17")
    pico = s[s["hora"] == 18]
    assert (pico["preco_eur_mwh"] == 4000.0).all()
    assert pico["erro_eur"].to_numpy() == pytest.approx((pico["erro_kwh"].abs() * 4).to_numpy())
    m = dp.metricas(s)
    assert m["erro_eur_total"] - m["erro_eur_total_sem_pico"] == pytest.approx(pico["erro_eur"].sum())


@sem_dados
def test_preco_negativo_gera_custo_negativo(prever_rapido):
    s = prever_rapido("2023-05-28")
    neg = s[(s["preco_eur_mwh"] < 0) & s["real_kwh"].notna()]
    assert neg["hora"].nunique() == 8 and (neg["erro_eur"] <= 0).all() and (neg["erro_eur"] < 0).any()


@sem_dados
def test_dia_2023_05_31_do_exemplo_do_readme_so_tem_preco_em_uma_hora(prever_rapido):
    """Caracterização (ressalva do qa.md): os preços terminam antes do alvo; o erro em € cobre só a hora 0."""
    s = prever_rapido("2023-05-31")
    assert set(s.loc[s["preco_eur_mwh"].notna(), "hora"]) == {0}
    assert int(s["erro_eur"].isna().sum()) == 2990 and len(s) == 3120


# ---------------------------------------------------------------- revisão 1

@sem_dados
def test_r1_periodo_aceito_nos_dados_reais_e_o_do_readme_sem_buraco_dentro(rodada, bases_reais):
    import modelo

    primeiro, ultimo = modelo.periodo_previsivel(rodada[2])
    assert (primeiro, ultimo) == (pd.Timestamp("2021-09-04"), pd.Timestamp("2023-05-31"))
    leiame = (RAIZ / "README.md").read_text(encoding="utf-8")
    assert f"{primeiro:%d/%m/%Y} a" in leiame and f"{ultimo:%d/%m/%Y}" in leiame
    # nenhum dia de dentro do período fica sem a foto do cliente de D-2 (senão voltaria o traceback)
    fotos = set(bases_reais["cliente"]["date"])
    assert set(pd.date_range(primeiro, ultimo) - pd.Timedelta(days=2)) <= fotos


@sem_dados
@pytest.mark.parametrize("dia", ["2021-09-03", "2023-06-01"])
def test_r1_vizinhos_do_periodo_real_falham_com_mensagem_antes_de_treinar(rodada, tmp_path, monkeypatch, dia):
    import modelo

    assert rodada[0].returncode == 0
    monkeypatch.setattr(modelo, "treinar", lambda *a, **k: pytest.fail("treinou fora do período"))
    with pytest.raises(job.ErroJob, match="de 2021-09-04 a 2023-05-31"):
        job.rodar_modelo(rodada[2], tmp_path, dia)
    assert not list(tmp_path.iterdir())


@sem_dados
def test_r1_primeiro_dia_do_periodo_real_roda_no_job(rodada, tmp_path):
    assert rodada[0].returncode == 0
    job.rodar_modelo(rodada[2], tmp_path, "2021-09-04")
    s = pd.read_parquet(tmp_path / "previsoes_modelo.parquet")
    validar_formato(s)
    assert len(s) and set(s["data"]) == {pd.Timestamp("2021-09-04")}


def test_r1_dia_fora_do_periodo_tambem_apaga_o_modelo_anterior(tmp_path, monkeypatch, capsys):
    bases = sinteticas.construir_bases()
    codigo, saida = rodar_job_sintetico(tmp_path, monkeypatch, bases, "2022-04-08")
    assert codigo == 0 and (saida / "previsoes_modelo.parquet").is_file()
    codigo, saida = rodar_job_sintetico(tmp_path, monkeypatch, bases, "2022-05-01")
    assert codigo == 1 and not (saida / "previsoes_modelo.parquet").exists()


@sem_dados
@pytest.mark.parametrize("dia", ["2023-05-30", "2023-03-26", "2022-10-30"])
def test_r1_dia_normal_e_de_troca_nao_geram_aviso_falso_de_tempo(prever_rapido, dia):
    with warnings.catch_warnings():
        warnings.filterwarnings("error", message="sem previsão do tempo")
        prever_rapido(dia)


@sem_dados
def test_r1_dia_sem_real_parcial_legenda_e_grafico(prever_rapido, tmp_path, monkeypatch):
    s = prever_rapido("2023-05-28")
    s.to_parquet(tmp_path / "previsoes_modelo.parquet", index=False)
    at = abrir_painel(monkeypatch, tmp_path)
    assert any(c.value.startswith("48 linhas sem valor real") for c in at.caption)
    serie = dp.serie_previsto_real(s)
    com_real = s[s["real_kwh"].notna()]
    assert serie["previsto_kwh"].sum() == pytest.approx(com_real["previsto_kwh"].sum())
    assert serie["real_kwh"].sum() == pytest.approx(com_real["real_kwh"].sum())


@sem_dados
def test_r1_trocar_de_fonte_depois_de_escolher_periodo_nao_quebra(rodada, modelo_job, monkeypatch):
    at = abrir_painel(monkeypatch, rodada[1])
    at.sidebar.selectbox[0].set_value("baseline").run()
    at.sidebar.date_input[0].set_value((pd.Timestamp("2023-04-01").date(), pd.Timestamp("2023-04-30").date())).run()
    assert not at.exception and at.metric
    at.sidebar.selectbox[0].set_value("modelo").run()
    assert not at.exception
    assert tuple(at.sidebar.date_input[0].value) == (D.date(), D.date())
    assert valor(at, "Linhas") == f"{len(modelo_job):,}"


@sem_dados
def test_r1_dia_d_anterior_a_linha_de_base_aparece_no_painel(rodada, prever_rapido, tmp_path, monkeypatch):
    """10/09/2021 é aceito pelo job e não existe na linha de base (que começa em 04/2022)."""
    shutil.copy(rodada[1] / "previsoes_baseline.parquet", tmp_path)
    s = prever_rapido("2021-09-10")
    s.to_parquet(tmp_path / "previsoes_modelo.parquet", index=False)
    at = abrir_painel(monkeypatch, tmp_path)
    assert tuple(at.sidebar.date_input[0].value) == (pd.Timestamp("2021-09-10").date(),) * 2
    assert valor(at, "Linhas") == f"{len(s):,}"
    assert list(at.dataframe[0].value["n"]) == [0, 0]  # sem linhas em comum, sem exceção
