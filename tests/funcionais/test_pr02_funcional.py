"""QA funcional do PR-02 (leitura e tratamento das bases).

Independente de tests/test_dados_*.py: as referências são recalculadas direto dos CSV brutos com pandas/zoneinfo,
sem importar as funções de tratamento. Só `dados.pipeline` (para gerar a saída numa pasta temporária) e
`dados.disponibilidade.disponivel_para` (objeto do critério 2) são exercitados.

Os testes que dependem dos dados reais pulam quando `data/extraido/` não existe.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[2]
BRUTO = RAIZ / "data" / "extraido"
TEM_DADOS = (BRUTO / "train.csv").exists() and (BRUTO / "forecast_weather.csv").exists()
pula = pytest.mark.skipif(not TEM_DADOS, reason="data/extraido/ ausente: baixe os dados (scripts/baixar_dados.sh)")

sys.path.insert(0, str(RAIZ / "src"))

DIAS_TROCA = ["2021-10-31", "2022-03-27", "2022-10-30", "2023-03-26"]


# ---------------------------------------------------------------- fixtures
@pytest.fixture(scope="session")
def saida(tmp_path_factory):
    if not TEM_DADOS:
        pytest.skip("data/extraido/ ausente")
    pasta = tmp_path_factory.mktemp("processado")
    r = subprocess.run([sys.executable, "-m", "dados.pipeline", "--entrada", str(BRUTO), "--saida", str(pasta)],
                       cwd=RAIZ, env={"PYTHONPATH": str(RAIZ / "src"), "PATH": "/usr/bin:/bin:/usr/local/bin"},
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    return pasta


@pytest.fixture(scope="session")
def t(saida):
    ler = lambda n: pd.read_parquet(saida / f"{n}.parquet")
    return {n: ler(n) for n in ["alvo", "cliente", "gas", "precos", "historico", "historico_condado",
                                "previsao", "previsao_condado", "calendario", "neve"]}


@pytest.fixture(scope="session")
def bruto():
    if not TEM_DADOS:
        pytest.skip("data/extraido/ ausente")
    return {
        "train": pd.read_csv(BRUTO / "train.csv", parse_dates=["datetime"]),
        "preco": pd.read_csv(BRUTO / "electricity_prices.csv", parse_dates=["forecast_date", "origin_date"]),
        "hist": pd.read_csv(BRUTO / "historical_weather.csv", parse_dates=["datetime"],
                            usecols=["datetime", "latitude", "longitude", "temperature", "snowfall", "data_block_id",
                                     "shortwave_radiation", "direct_solar_radiation", "diffuse_radiation"]),
        "prev": pd.read_csv(BRUTO / "forecast_weather.csv", parse_dates=["origin_datetime", "forecast_datetime"],
                            usecols=["latitude", "longitude", "origin_datetime", "forecast_datetime", "hours_ahead",
                                     "temperature", "direct_solar_radiation", "surface_solar_radiation_downwards"]),
        "cli": pd.read_csv(BRUTO / "client.csv", parse_dates=["date"]),
        "gas": pd.read_csv(BRUTO / "gas_prices.csv", parse_dates=["forecast_date", "origin_date"]),
        "est": pd.read_csv(BRUTO / "weather_station_to_county_mapping.csv"),
    }


@pytest.fixture(scope="session")
def bruto_neve():
    if not TEM_DADOS:
        pytest.skip("data/extraido/ ausente")
    f = pd.read_csv(BRUTO / "forecast_weather.csv", usecols=["snowfall"])["snowfall"]
    return {"neg": int((f < 0).sum()), "min": float(f.min())}


def bases(t):
    return {k: t[k] for k in ["alvo", "cliente", "gas", "precos", "historico", "previsao", "calendario", "neve"]}


def disp(t, dia):
    from dados.disponibilidade import disponivel_para
    return disponivel_para(dia, bases(t))


# ---------------------------------------------------- critério 1: contagens
@pula
def test_c1_528_alvos_nulos_descartados_e_so_eles(t, bruto):
    tr = bruto["train"]
    nulos = tr[tr["target"].isna()]
    assert len(nulos) == 528
    assert nulos.groupby(nulos["datetime"].dt.strftime("%Y-%m-%d")).size().to_dict() == {
        "2021-10-31": 126, "2022-03-27": 134, "2022-10-30": 136, "2023-03-26": 132}
    assert (nulos["datetime"].dt.hour == 3).all()
    a = t["alvo"]
    assert len(a) == len(tr) - 528 and a["target"].notna().all()
    assert set(a["row_id"]) == set(tr.loc[tr["target"].notna(), "row_id"])
    # soma do alvo preservada (nenhum valor alterado)
    assert a["target"].sum() == pytest.approx(tr["target"].sum(), rel=1e-12)


@pula
def test_c1_cerca_de_448_linhas_nas_trocas_de_horario(t, bruto):
    h = bruto["hist"]
    # recalcula a hora local direto do rótulo UTC+3 fixo
    utc = h["datetime"].dt.tz_localize("Etc/GMT-3").dt.tz_convert("UTC")
    local = utc.dt.tz_convert("Europe/Tallinn").dt.tz_localize(None)
    h = h.assign(local=local)
    est = h[["latitude", "longitude"]].drop_duplicates()
    assert len(est) == 112
    dup = h.duplicated(["latitude", "longitude", "local"], keep=False)
    # exclui as 4 duplicatas do CSV bruto (não são troca de horário)
    dup_csv = h.duplicated(["latitude", "longitude", "datetime"], keep=False)
    assert dup_csv.sum() == 4
    assert (dup & ~dup_csv).sum() == 448  # 2 cópias x 112 estações x 2 outonos
    sai = t["historico"]
    assert int(sai["hora_repetida"].sum()) == 448
    # horas inexistentes na primavera: 2 x 112 = 224 posições vazias
    horas = pd.date_range(sai["datetime"].min(), sai["datetime"].max(), freq="h")
    ausentes = horas.difference(pd.DatetimeIndex(sai["datetime"].unique()))
    assert [str(x) for x in ausentes] == ["2022-03-27 03:00:00", "2023-03-26 03:00:00"]
    assert len(ausentes) * len(est) == 224
    assert 448 + 224 == 672


@pula
def test_c1_conversao_de_fuso_desloca_so_o_horario_padrao(t, bruto):
    h = bruto["hist"]
    utc = h["datetime"].dt.tz_localize("Etc/GMT-3").dt.tz_convert("UTC")
    off = utc.dt.tz_convert("Europe/Tallinn").dt.tz_localize(None) - h["datetime"]
    assert set(off.unique()) == {pd.Timedelta(0), pd.Timedelta(hours=-1)}
    esperado_deslocadas = int((off != pd.Timedelta(0)).sum())
    assert esperado_deslocadas == 790274  # sobre as 1.710.802 linhas brutas (docs/tratamento.md)
    sai = t["historico"]
    # a saída perde as 4 duplicatas do CSV (todas em novembro, horário padrão, logo deslocadas)
    assert int((sai["datetime"] != sai["datetime_rotulo"]).sum()) == esperado_deslocadas - 4
    assert ((sai["datetime_rotulo"] - sai["datetime"]).isin([pd.Timedelta(0), pd.Timedelta(hours=1)])).all()


@pula
def test_c1_contagens_json_bate_com_a_saida(saida, t):
    j = json.loads((saida / "contagens.json").read_text())
    assert j["alvo"]["alvos_nulos_descartados"] == 528
    assert j["alvo"]["linhas_saida"] == len(t["alvo"])
    assert j["historico"]["linhas_saida"] == len(t["historico"])
    assert j["previsao"]["linhas_saida"] == len(t["previsao"])
    assert j["precos"]["linhas_saida"] == len(t["precos"])


# ---------------------------------------------------- critério 3: junções
@pula
def test_c3_nenhuma_juncao_duplica_linhas(t, bruto):
    assert len(t["previsao"]) == len(bruto["prev"])
    assert len(t["historico"]) == len(bruto["hist"]) - 4
    assert len(t["precos"]) == len(bruto["preco"]) and len(t["gas"]) == len(bruto["gas"])
    assert len(t["cliente"]) == len(bruto["cli"])
    assert not t["previsao"].duplicated(["latitude", "longitude", "origin_datetime", "hours_ahead"]).any()
    assert not t["historico"].duplicated(["latitude", "longitude", "datetime", "ocorrencia"]).any()
    assert not t["historico_condado"].duplicated(["county", "datetime", "ocorrencia"]).any()
    assert not t["previsao_condado"].duplicated(["county", "origin_datetime", "hours_ahead"]).any()
    assert not t["neve"].duplicated(["county", "dia"]).any()
    assert not t["calendario"].duplicated("data").any()
    # a soma de uma coluna do bruto é preservada na tabela por estação (a junção não multiplicou nada)
    assert t["previsao"]["temperature"].sum() == pytest.approx(bruto["prev"]["temperature"].sum(), rel=1e-12)


# ---------------------------------------------------- H02/H27: preços
@pula
def test_precos_somam_1h_sem_alterar_valores_picos_e_negativos(t, bruto):
    p, b = t["precos"], bruto["preco"]
    assert (p["datetime_local"] - p["forecast_date"] == pd.Timedelta(hours=1)).all()
    assert (p["origin_local"] - p["origin_date"] == pd.Timedelta(hours=1)).all()
    assert p["euros_per_mwh"].sum() == pytest.approx(b["euros_per_mwh"].sum(), rel=1e-12)
    # pico e preços negativos intocados (sem clip, sem winsorização)
    assert p["euros_per_mwh"].max() == b["euros_per_mwh"].max() == 4000.0
    assert (p["euros_per_mwh"] < 0).sum() == (b["euros_per_mwh"] < 0).sum() > 0
    assert p["euros_per_mwh"].min() == b["euros_per_mwh"].min()
    # o pico de 4.000 €/MWh (17h CET) vira 18h local (H02)
    pico = p.loc[p["euros_per_mwh"] == 4000.0].iloc[0]
    assert str(pico["forecast_date"]) == "2022-08-17 17:00:00" and str(pico["datetime_local"]) == "2022-08-17 18:00:00"


@pula
def test_precos_duas_horas_ausentes_na_primavera_e_hora_de_troca_no_outono(t):
    p = t["precos"]
    assert not p["forecast_date"].duplicated().any()
    # no CSV (CET, coluna original) faltam as 02:00 CET dos dois dias de primavera; em hora local são as 03:00
    orig = pd.date_range(p["forecast_date"].min(), p["forecast_date"].max(), freq="h")
    faltam = orig.difference(pd.DatetimeIndex(p["forecast_date"]))
    assert [str(x) for x in faltam] == ["2022-03-27 02:00:00", "2023-03-26 02:00:00"]
    loc = pd.date_range(p["datetime_local"].min(), p["datetime_local"].max(), freq="h")
    faltam_loc = loc.difference(pd.DatetimeIndex(p["datetime_local"]))
    assert [str(x) for x in faltam_loc] == ["2022-03-27 03:00:00", "2023-03-26 03:00:00"]
    assert int(p["hora_troca"].sum()) == 2
    # as duas horas repetidas do outono: 02:00 CET (= 03:00 local) de 31/10/2021 e 30/10/2022
    assert p.loc[p["hora_troca"], "forecast_date"].astype(str).tolist() == ["2021-10-31 02:00:00", "2022-10-30 02:00:00"]


# ---------------------------------------------------- H13: radiação
@pula
def test_radiacao_prevista_truncada_em_zero_sem_mexer_nos_positivos(t, bruto):
    b, s = bruto["prev"], t["previsao"]
    for c in ["direct_solar_radiation", "surface_solar_radiation_downwards"]:
        assert (s[c].dropna() >= 0).all()
        neg = (b[c] < 0).sum()
        assert neg > 0
        assert (s[c] == 0).sum() - (b[c] == 0).sum() == neg
        assert s[c].isna().sum() == b[c].isna().sum()  # nulos permanecem nulos (não imputa)
        pos = b[c] > 0
        assert (s.loc[pos.values, c].values == b.loc[pos, c].values).all()
    assert b["direct_solar_radiation"].lt(0).sum() == 61559 and b["surface_solar_radiation_downwards"].lt(0).sum() == 41682
    # histórico não tem negativos e não foi tocado
    assert (t["historico"][["shortwave_radiation", "direct_solar_radiation", "diffuse_radiation"]] >= 0).all().all()


@pula
def test_previsao_chaves_repetidas_do_outono_ficam_distintas(t, bruto):
    b = bruto["prev"]
    rep = b.duplicated(["latitude", "longitude", "forecast_datetime", "origin_datetime"], keep=False)
    assert rep.sum() == 896  # 448 chaves x 2 cópias
    s = t["previsao"]
    assert int(s["hora_repetida"].sum()) == 896
    assert set(s["ocorrencia"].unique()) == {1, 2}


# ---------------------------------------------------- estação → condado, condado 12
@pula
def test_mapeamento_estacao_condado_e_condado_12(t, bruto):
    m = bruto["est"].dropna(subset=["county"]).copy()
    m["la"], m["lo"] = m["latitude"].round(1), m["longitude"].round(1)
    assert len(m) == 49 and sorted(set(m["county"].astype(int))) == [c for c in range(16) if c != 12]
    # as 49 estações casam com o histórico depois do arredondamento (a 58,49999 do arquivo não pode ficar de fora)
    hc = bruto["hist"][["latitude", "longitude"]].drop_duplicates()
    hc = hc.assign(la=hc["latitude"].round(1), lo=hc["longitude"].round(1))
    assert len(hc.merge(m[["la", "lo"]].drop_duplicates(), on=["la", "lo"])) == 49
    pc = t["previsao_condado"]
    assert sorted(pc["county"].unique()) == list(range(16))
    assert pc.loc[pc["county"] == 12, "media_nacional"].all()
    assert not pc.loc[pc["county"] != 12, "media_nacional"].any()
    assert (pc.loc[pc["county"] == 12, "n_estacoes"] == 112).all()
    # condado 12 = média das 112 estações, conferida numa hora qualquer
    pv = bruto["prev"]
    ref = pv[(pv["origin_datetime"] == pd.Timestamp("2022-07-01 02:00")) & (pv["hours_ahead"] == 30)]
    assert len(ref) == 112
    esperado = ref["temperature"].mean()
    # (máscara booleana: DataFrame.query com string contra datetime64[us] devolve vazio nesta versão do pandas)
    obtido = pc.loc[(pc["county"] == 12) & (pc["origin_datetime"] == pd.Timestamp("2022-07-01 02:00")) & (pc["hours_ahead"] == 30), "temperature"]
    assert len(obtido) == 1 and obtido.iloc[0] == pytest.approx(esperado, rel=1e-9)
    hc12 = t["historico_condado"]
    assert hc12.loc[hc12["county"] == 12, "media_nacional"].all()
    assert sorted(hc12["county"].unique()) == list(range(16))


@pula
def test_condados_com_estacao_nao_incluem_estacoes_de_outros(t, bruto):
    m = bruto["est"].dropna(subset=["county"]).copy()
    m["la"], m["lo"] = m["latitude"].round(1), m["longitude"].round(1)
    n = m.groupby("county").size()
    pc = t["previsao_condado"]
    obt = pc[pc["county"] != 12].groupby("county")["n_estacoes"].agg(["min", "max"])
    for c, linha in obt.iterrows():
        assert linha["min"] == linha["max"] == n[c], c


# ---------------------------------------------------- calendário e neve
@pula
def test_calendario_feriados_estonia(t):
    k = t["calendario"].set_index("data")
    assert len(k) == 637 and k.index.is_monotonic_increasing
    assert (k.index.to_series().diff().dropna() == pd.Timedelta(days=1)).all()
    for d in ["2022-01-01", "2022-02-24", "2022-06-24", "2022-12-25", "2021-12-24", "2023-05-01"]:
        assert bool(k.loc[d, "feriado"]), d
    assert not bool(k.loc["2022-03-02", "feriado"])
    assert bool(k.loc["2022-02-23", "vespera_feriado"]) and bool(k.loc["2022-12-31", "vespera_feriado"])
    assert bool(k.loc["2022-03-05", "fim_de_semana"]) and not bool(k.loc["2022-03-07", "fim_de_semana"])
    assert k.loc["2022-03-07", "dia_semana"] == 0  # segunda
    assert k["feriado"].sum() == 21


@pula
def test_neve_cobertura_e_sazonalidade(t):
    n = t["neve"]
    assert len(n) == 16 * 637 and n.groupby("county").size().nunique() == 1
    assert n["neve_acumulada_cm"].notna().all()
    verao = n[n["dia"].dt.month.isin([6, 7, 8])]
    assert not verao["com_neve"].any()
    assert (n["com_neve"] == (n["neve_acumulada_cm"] >= 1.0)).all()
    assert n["neve_obs_cm"].notna().all()


@pula
def test_neve_acumulada_nao_e_negativa(t):
    """Neve acumulada em cm é uma quantidade física: não pode ser negativa."""
    n = t["neve"]
    neg = n[n["neve_acumulada_cm"] < 0]
    assert len(neg) == 0, f"{len(neg)} condado-dias com neve acumulada negativa (mín. {n['neve_acumulada_cm'].min():.4f} cm)"


@pula
def test_neve_prevista_negativa_vem_do_bruto(bruto_neve):
    """Diagnóstico da falha acima: a previsão traz snowfall levemente negativo e o PR só trunca a radiação (H13)."""
    assert bruto_neve["neg"] > 0 and bruto_neve["min"] > -1e-3  # ruído numérico, não neve real


# ---------------------------------------------------- critério 2: relógio das 11h de D-1
@pula
@pytest.mark.parametrize("dia", ["2021-09-04", "2021-12-15", "2022-03-27", "2022-07-10", "2022-10-30", "2023-03-26", "2023-05-31"])
def test_c2_funcao_nao_devolve_nada_depois_das_11h_de_d1(t, dia):
    D = pd.Timestamp(dia)
    s = disp(t, dia)
    assert s["alvo"]["datetime"].max() < D - pd.Timedelta(days=1)            # até 23h de D-2
    assert s["cliente"]["date"].max() <= D - pd.Timedelta(days=2)
    assert s["precos"]["forecast_date"].max() <= D - pd.Timedelta(hours=1)     # preços até D-1 23h CET
    assert s["precos"]["origin_date"].max() < D - pd.Timedelta(days=1)
    assert s["gas"]["forecast_date"].max() < D
    # histórico pelo rótulo bruto: ≤ D-1 10:00 (= data_block_id do dia D)
    assert s["historico"]["datetime_rotulo"].max() <= D - pd.Timedelta(hours=14)
    # previsão: só rodada de D-1, só horas de D
    pv = s["previsao"]
    assert len(pv) > 0
    assert (pv["origin_datetime"].dt.normalize() == D - pd.Timedelta(days=1)).all()
    assert (pv["forecast_datetime"].dt.normalize() == D).all()
    assert pv["hours_ahead"].between(22, 46).all()
    assert s["calendario"]["data"].max() <= D and s["neve"]["dia"].max() <= D


@pula
@pytest.mark.parametrize("dia", ["2021-09-10", "2022-03-27", "2022-10-30", "2023-01-15"])
def test_c2_invariancia_a_mudancas_apos_o_corte(t, dia):
    """Se envenenarmos tudo que vem depois do corte, a saída não muda; se for lido, o teste quebra."""
    D = pd.Timestamp(dia)
    base = disp(t, dia)
    b = bases(t)
    nb = {k: v.copy() for k, v in b.items()}
    nb["alvo"].loc[nb["alvo"]["datetime"] >= D - pd.Timedelta(days=1), "target"] = 1e9
    nb["cliente"].loc[nb["cliente"]["date"] > D - pd.Timedelta(days=2), "installed_capacity"] = 1e9
    nb["precos"].loc[nb["precos"]["forecast_date"] >= D, "euros_per_mwh"] = 1e9
    nb["gas"].loc[nb["gas"]["forecast_date"] >= D, "lowest_price_per_mwh"] = 1e9
    nb["historico"].loc[nb["historico"]["datetime_rotulo"] > D - pd.Timedelta(hours=14), "temperature"] = 1e9
    f = nb["previsao"]
    f.loc[f["origin_datetime"].dt.normalize() >= D, "temperature"] = 1e9      # rodadas de D e posteriores
    from dados.disponibilidade import disponivel_para
    novo = disponivel_para(dia, nb)
    for k in base:
        pd.testing.assert_frame_equal(base[k].reset_index(drop=True), novo[k].reset_index(drop=True), obj=k)


@pula
def test_c2_historico_confere_com_data_block_id_do_arquivo(t, bruto):
    """Verdade independente: o data_block_id do CSV diz quando cada linha chegou."""
    h = bruto["hist"]
    # bloco de D = dias desde 2021-09-01 (o data_block_id 1 é a previsão de 2021-09-02)
    D = pd.Timestamp("2022-10-30")
    bloco = (D - pd.Timestamp("2021-09-01")).days
    esperado = h[h["data_block_id"] <= bloco]
    s = disp(t, "2022-10-30")["historico"]
    # as 4 duplicatas brutas são descartadas pelo PR (data_block_id 439); aqui só importa o recorte
    assert len(s) == len(esperado)
    assert s["datetime_rotulo"].max() == esperado["datetime"].max()


@pula
def test_c2_nao_modifica_as_entradas(t):
    b = bases(t)
    antes = {k: len(v) for k, v in b.items()}
    from dados.disponibilidade import disponivel_para
    s = disponivel_para("2022-06-01", b)
    s["alvo"].loc[:, "target"] = -1
    assert {k: len(v) for k, v in b.items()} == antes
    assert (b["alvo"]["target"] != -1).any()


# ---------------------------------------------------- casos extremos
@pula
def test_extremo_primeiros_dias_sem_dados_de_cliente_e_alvo(t):
    """Os primeiros dias não quebram: devolvem tabelas vazias (ou curtas), sem NaN inventado."""
    for dia in ["2021-09-01", "2021-09-02", "2021-09-03"]:
        s = disp(t, dia)
        assert len(s["cliente"]) == 0 or s["cliente"]["date"].max() <= pd.Timestamp(dia) - pd.Timedelta(days=2)
        assert len(s["alvo"]) == 0 or s["alvo"]["datetime"].max() < pd.Timestamp(dia) - pd.Timedelta(days=1)
    s = disp(t, "2021-09-01")
    assert len(s["alvo"]) == 0 and len(s["cliente"]) == 0
    # D = 2021-09-03: só a foto de 2021-09-01 existe
    s = disp(t, "2021-09-03")
    assert sorted(s["cliente"]["date"].unique()) == [pd.Timestamp("2021-09-01")]
    assert sorted(s["alvo"]["datetime"].dt.normalize().unique()) == [pd.Timestamp("2021-09-01")]


@pula
def test_extremo_segmento_que_aparece_sem_historico_e_segmento_que_some(t, bruto):
    a = bruto["train"]
    seg = ["county", "is_business", "product_type", "is_consumption"]
    ini = a.groupby(seg)["datetime"].min()
    fim = a.groupby(seg)["datetime"].max()
    tarde = ini[ini > a["datetime"].min() + pd.Timedelta(days=3)]
    cedo = fim[fim < a["datetime"].max() - pd.Timedelta(days=3)]
    # qualquer que seja o caso encontrado nos dados, a função não inventa histórico antes do início do segmento
    if len(tarde):
        chave = tarde.index[0]
        D = tarde.iloc[0].normalize() + pd.Timedelta(days=1)  # D-2 anterior ao primeiro alvo
        s = disp(t, D)["alvo"]
        m = (s[["county", "is_business", "product_type", "is_consumption"]] == list(chave)).all(axis=1)
        assert m.sum() == 0
    if len(cedo):
        chave = cedo.index[0]
        D = fim.loc[chave].normalize() + pd.Timedelta(days=10)
        s = disp(t, D)["alvo"]
        m = (s[["county", "is_business", "product_type", "is_consumption"]] == list(chave)).all(axis=1)
        assert m.sum() > 0 and s.loc[m, "datetime"].max() == fim.loc[chave]  # histórico do que sumiu permanece
    if not len(tarde) and not len(cedo):
        pytest.skip("nenhum segmento aparece tarde ou some nos dados reais (caso coberto só em teste sintético)")


@pula
def test_extremo_dia_de_troca_previsao_e_historico(t):
    # primavera: sem 03:00 local; outono: 03:00 duas vezes
    pv = disp(t, "2022-03-27")["previsao"]
    assert pv.groupby(["latitude", "longitude"]).size().eq(23).all()
    assert not (pv["forecast_datetime"].dt.hour == 3).any()
    pv = disp(t, "2022-10-30")["previsao"]
    assert pv.groupby(["latitude", "longitude"]).size().eq(25).all()
    assert (pv["hora_repetida"].sum()) == 2 * 112
    # dia normal
    pv = disp(t, "2022-06-15")["previsao"]
    assert pv.groupby(["latitude", "longitude"]).size().eq(24).all()


@pula
def test_extremo_dia_de_troca_alvo_sem_nulos_e_sem_hora_3_no_alvo_das_trocas(t):
    a = t["alvo"]
    for d in DIAS_TROCA:
        dia = a[a["datetime"].dt.strftime("%Y-%m-%d") == d]
        assert dia["target"].notna().all()
        assert not (dia["datetime"].dt.hour == 3).any()


@pula
def test_extremo_previsao_completa_por_condado_em_dias_normais(t):
    """Nenhum condado fica sem previsão no dia D (inclusive o 12, que recebe a média nacional)."""
    pc = t["previsao_condado"]
    for D in ["2021-12-01", "2022-06-15", "2023-05-31"]:
        d = pd.Timestamp(D)
        m = pc[(pc["origin_datetime"].dt.normalize() == d - pd.Timedelta(days=1)) & (pc["forecast_datetime"].dt.normalize() == d)]
        assert sorted(m["county"].unique()) == list(range(16))
        assert m.groupby("county").size().eq(24).all()


def test_extremo_previsao_ausente_para_um_condado_nao_inventa_valor():
    """Sintético: se uma estação não tem previsão em D, a função não preenche nada nem quebra."""
    from dados.disponibilidade import disponivel_para
    f = pd.DataFrame({
        "latitude": [58.0, 58.0, 59.0], "longitude": [25.0, 25.0, 25.0],
        "origin_datetime": pd.to_datetime(["2022-06-09 02:00"] * 3),
        "forecast_datetime": pd.to_datetime(["2022-06-10 00:00", "2022-06-10 01:00", "2022-06-11 00:00"]),
        "hours_ahead": [22, 23, 46], "temperature": [1.0, 2.0, 3.0]})
    r = disponivel_para("2022-06-10", {"previsao": f})["previsao"]
    assert len(r) == 2 and set(r["latitude"]) == {58.0}   # a estação 59 não tem D: simplesmente não aparece
    vazio = disponivel_para("2022-06-10", {"previsao": f.iloc[0:0]})["previsao"]
    assert len(vazio) == 0


def test_extremo_precos_negativos_e_pico_sao_preservados_pela_funcao():
    from dados.disponibilidade import disponivel_para
    p = pd.DataFrame({
        "forecast_date": pd.to_datetime(["2022-08-17 17:00", "2022-08-17 18:00", "2022-08-18 03:00"]),
        "origin_date": pd.to_datetime(["2022-08-16 17:00", "2022-08-16 18:00", "2022-08-17 03:00"]),
        "euros_per_mwh": [4000.0, -50.0, 99.0]})
    r = disponivel_para("2022-08-18", {"precos": p})["precos"]
    assert r["euros_per_mwh"].tolist() == [4000.0, -50.0]
    r = disponivel_para("2022-08-17", {"precos": p})["precos"]
    assert len(r) == 0


def test_extremo_funcao_sem_nenhuma_base_e_dia_como_texto_ou_timestamp():
    from dados.disponibilidade import disponivel_para
    assert disponivel_para("2022-01-01", {}) == {}
    a = pd.DataFrame({"datetime": pd.to_datetime(["2021-12-30 23:00", "2021-12-31 00:00"]), "target": [1.0, 2.0]})
    r1 = disponivel_para("2022-01-01", {"alvo": a})["alvo"]
    r2 = disponivel_para(pd.Timestamp("2022-01-01 15:30"), {"alvo": a})["alvo"]  # hora do dia é ignorada
    assert r1["target"].tolist() == [1.0] == r2["target"].tolist()


# ---------------------------------------------------- critério 4 e requirements
def test_c4_nenhum_arquivo_de_data_no_git():
    r = subprocess.run(["git", "ls-files", "data"], cwd=RAIZ, capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == ""
    hist = subprocess.run(["git", "log", "--all", "--name-only", "--pretty=format:", "--", "data/"],
                          cwd=RAIZ, capture_output=True, text=True).stdout
    assert hist.strip() == "", "arquivos de data/ aparecem no histórico"
    ig = subprocess.run(["git", "check-ignore", "data/processado/alvo.parquet", "data/raw/enefit.zip"],
                        cwd=RAIZ, capture_output=True, text=True)
    assert len(ig.stdout.split()) == 2
    grandes = subprocess.run(["git", "ls-files", "*.parquet", "*.csv", "*.zip", "*.json"], cwd=RAIZ, capture_output=True, text=True).stdout.split()
    assert not [x for x in grandes if x.startswith("data/")]
    assert not [x for x in grandes if (RAIZ / x).exists() and (RAIZ / x).stat().st_size > 5_000_000], "arquivo grande no Git"


def test_requirements_lista_as_dependencias_usadas():
    txt = (RAIZ / "requirements.txt").read_text().lower()
    for pacote in ["pandas", "pyarrow", "numpy", "holidays"]:
        assert pacote in txt, pacote
    assert "holidays==" in txt  # versão fixada (gravada em versao_holidays)


# ======================================================================================================
# Revisão 3 (decisão 15): truncagem em zero de `snowfall` e `total_precipitation` previstos.
# As referências saem dos CSV brutos (pandas puro, sem importar as funções de tratamento). Memória: só as colunas
# necessárias, e um único cálculo pesado por sessão (fixture `prec`).
# ======================================================================================================
COLS_PREC = ["snowfall", "total_precipitation"]


@pytest.fixture(scope="session")
def prec(t):
    """Bruto da previsão (colunas de precipitação) e a média por condado, com e sem truncagem, chaveada como a saída."""
    if not TEM_DADOS:
        pytest.skip("data/extraido/ ausente")
    p = pd.read_csv(BRUTO / "forecast_weather.csv",
                    usecols=["latitude", "longitude", "origin_datetime", "hours_ahead", *COLS_PREC],
                    parse_dates=["origin_datetime"])
    est = pd.read_csv(BRUTO / "weather_station_to_county_mapping.csv").dropna(subset=["county"])
    est["la"], est["lo"] = est["latitude"].round(1), est["longitude"].round(1)
    est["county"] = est["county"].astype(int)
    q = p.assign(la=p["latitude"].round(1), lo=p["longitude"].round(1))
    q = q.merge(est[["la", "lo", "county"]], on=["la", "lo"], how="inner")
    for c in COLS_PREC:
        q[c + "_t"] = q[c].clip(lower=0)
    chave = ["county", "origin_datetime", "hours_ahead"]
    med = q.groupby(chave)[[*COLS_PREC, *[c + "_t" for c in COLS_PREC]]].mean()
    # condado 12 (sem estação): média das 112 estações
    nac = p.assign(**{c + "_t": p[c].clip(lower=0) for c in COLS_PREC})
    nac = nac.groupby(["origin_datetime", "hours_ahead"])[[*COLS_PREC, *[c + "_t" for c in COLS_PREC]]].mean()
    nac["county"] = 12
    nac = nac.reset_index().set_index(chave)
    med = pd.concat([med.reset_index().assign(county=lambda d: d["county"].astype(int)).set_index(chave), nac])
    return {"bruto": p, "med": med}


@pula
def test_r3_a_negativos_no_bruto_e_truncagem_na_previsao(saida, t, prec):
    b, s = prec["bruto"], t["previsao"]
    neg = {c: int((b[c] < 0).sum()) for c in COLS_PREC}
    assert neg == {"snowfall": 36466, "total_precipitation": 79808}
    cont = json.loads((saida / "contagens.json").read_text())["previsao"]["negativos_truncados_em_zero"]
    assert cont["snowfall"] == 36466 and cont["total_precipitation"] == 79808
    assert cont["direct_solar_radiation"] == 61559 and cont["surface_solar_radiation_downwards"] == 41682
    # alinha saída e bruto pela chave (latitude, longitude, origem, hours_ahead), não pela posição
    k = ["latitude", "longitude", "origin_datetime", "hours_ahead"]
    m = b.merge(s[[*k, *COLS_PREC]], on=k, how="inner", suffixes=("_b", "_s"), validate="1:1")
    assert len(m) == len(b) == len(s) == 3424512
    for c in COLS_PREC:
        assert (s[c].dropna() >= 0).all()
        x, y = m[c + "_b"], m[c + "_s"]
        assert x.isna().sum() == y.isna().sum()
        pos = x > 0
        assert (y[pos] == x[pos]).all()                     # positivos inalterados
        assert (y[x < 0] == 0).all()                        # negativos viram zero
        assert (y == 0).sum() - (x == 0).sum() == neg[c]    # nenhum zero a mais além dos truncados
        assert (x[x < 0] > -1e-3).all()                     # ruído numérico, não neve/chuva real


@pula
def test_r3_b_truncagem_por_estacao_antes_da_media_por_condado(t, prec):
    pc, med = t["previsao_condado"], prec["med"]
    for c in COLS_PREC:
        assert (pc[c].dropna() >= 0).all()
    chave = ["county", "origin_datetime", "hours_ahead"]
    x = pc[[*chave, *COLS_PREC]].set_index(chave).join(med, rsuffix="_ref", how="left", lsuffix="")
    assert len(x) == len(pc) == 489216 and x[[c + "_t" for c in COLS_PREC]].notna().all().all()
    for c in COLS_PREC:
        assert np.allclose(x[c].to_numpy(), x[c + "_t"].to_numpy(), rtol=1e-9, atol=1e-15)
    for c in COLS_PREC:  # truncar antes da média nunca reduz o valor (a média das brutas é um piso)
        assert (x[c] >= x[c + "_ref"] - 1e-15).all()


@pula
@pytest.mark.parametrize("coluna", COLS_PREC)
def test_r3_b_condado_hora_conferido_contra_o_bruto(t, prec, coluna):
    """Dois condado-horas em que alguma estação tinha valor negativo: a saída é a média das estações truncadas, que
    difere da média das brutas (provando que a truncagem é por estação, antes da média)."""
    pc, med = t["previsao_condado"], prec["med"]
    d = med[(med[coluna + "_t"] - med[coluna]) > 1e-12]
    d = d[d.index.get_level_values("county") != 12]
    assert len(d) > 0
    for idx in [d.index[0], d.index[len(d) // 2]]:
        cond, origem, h = idx
        ref = pc[(pc["county"] == cond) & (pc["origin_datetime"] == origem) & (pc["hours_ahead"] == h)]
        assert len(ref) == 1
        assert ref[coluna].iloc[0] == pytest.approx(d.loc[idx, coluna + "_t"], rel=1e-9, abs=1e-15)
        assert ref[coluna].iloc[0] > d.loc[idx, coluna]       # a média das brutas seria menor
        assert ref[coluna].iloc[0] >= 0


@pula
def test_r3_c_historico_sem_negativos_e_nao_alterado(t):
    cols = ["datetime", "latitude", "longitude", "rain", "snowfall", "temperature", "shortwave_radiation"]
    b = pd.read_csv(BRUTO / "historical_weather.csv", usecols=cols)
    for c in ["rain", "snowfall", "shortwave_radiation"]:
        assert (b[c].dropna() >= 0).all()                         # o bruto não tem negativos
    h = t["historico"]
    for c in ["rain", "snowfall", "shortwave_radiation"]:
        assert (h[c].dropna() >= 0).all()
    # nenhum valor mudou: mesma chave de rótulo bruto, mesmos valores (4 duplicatas do bruto descartadas)
    chave_b = ["datetime", "latitude", "longitude"]
    duplicadas = b.duplicated(chave_b, keep=False)         # chaves repetidas no CSV bruto: tratadas à parte (decisão 1)
    b = b[~duplicadas]
    h = h.assign(datetime=h["datetime_rotulo"].astype(str)) if h["datetime_rotulo"].dtype == object else \
        h.assign(datetime=h["datetime_rotulo"].dt.strftime("%Y-%m-%d %H:%M:%S"))
    m = b.merge(h[["datetime", "latitude", "longitude", "rain", "snowfall", "temperature", "shortwave_radiation"]],
                on=["datetime", "latitude", "longitude"], suffixes=("_b", "_h"), validate="1:1")
    assert len(m) == len(b) == 1710802 - int(duplicadas.sum())
    for c in ["rain", "snowfall", "temperature", "shortwave_radiation"]:
        x, y = m[c + "_b"], m[c + "_h"]
        assert (x.isna() == y.isna()).all() and (x.dropna() == y.dropna()).all(), c
    assert t["historico"].shape[0] == 1710798


def _neve_sem_truncagem(t, prec):
    """Neve acumulada recalculada sem a truncagem: troca a neve prevista (cm) pela média das estações brutas."""
    pc = t["previsao_condado"][["county", "origin_datetime", "hours_ahead", "forecast_datetime"]].copy()
    chave = ["county", "origin_datetime", "hours_ahead"]
    pc = pc.join(prec["med"][["snowfall", "snowfall_t"]], on=chave)
    pc = pc[pc["origin_datetime"].dt.normalize() + pd.Timedelta(days=1) == pc["forecast_datetime"].dt.normalize()]
    pc["dia"] = pc["forecast_datetime"].dt.normalize()
    soma = pc.groupby(["county", "dia"])[["snowfall", "snowfall_t"]].sum() * 1000.0
    n = t["neve"].set_index(["county", "dia"])
    j = n.join(soma, how="left").fillna({"snowfall": 0.0, "snowfall_t": 0.0})
    return j


@pula
def test_r3_d_com_neve_e_contagem_de_inverno_permanecem(t, prec):
    n = t["neve"]
    assert len(n) == 10192
    assert (n["com_neve"] == (n["neve_acumulada_cm"] >= 1.0)).all()
    inverno = n[n["dia"].dt.month.isin([11, 12, 1, 2, 3])]
    assert round(100 * inverno["com_neve"].mean(), 1) == 49.4
    j = _neve_sem_truncagem(t, prec)
    # a reconstrução da parte prevista reproduz a coluna gravada (valida a regra de seleção da rodada)
    assert np.allclose(j["snowfall_t"], j["neve_prev_cm"], rtol=1e-9, atol=1e-9)
    sem = j["neve_acumulada_cm"] - j["snowfall_t"] + j["snowfall"]
    assert ((sem >= 1.0) == j["com_neve"]).all()                 # nenhum com_neve muda
    assert round(100 * (sem[inverno.set_index(["county", "dia"]).index] >= 1.0).mean(), 1) == 49.4
    diff = (j["neve_acumulada_cm"] - sem).abs()
    assert int((diff > 1e-12).sum()) == 2815  # 1e-12: piso do ruído de ponto flutuante
    assert diff.max() < 0.003 and round(diff.max(), 4) == 0.0023
    assert int((sem < 0).sum()) == 180 and sem.min() < 0 and round(sem.min(), 4) == -0.0019
    assert (j["neve_acumulada_cm"] >= 0).all()


@pula
def test_r3_e_decisao_15_e_doc_batem_com_os_numeros_medidos(prec, t):
    br = lambda v: f"{v:,}".replace(",", ".")
    b = prec["bruto"]
    n_s, n_p = int((b["snowfall"] < 0).sum()), int((b["total_precipitation"] < 0).sum())
    dec = (RAIZ / "hipoteses" / "decisoes.md").read_text()
    doc = (RAIZ / "docs" / "tratamento.md").read_text()
    j = _neve_sem_truncagem(t, prec)
    sem = j["neve_acumulada_cm"] - j["snowfall_t"] + j["snowfall"]
    mudou = int(((j["neve_acumulada_cm"] - sem).abs() > 1e-12).sum())
    dmax = f"{(j['neve_acumulada_cm'] - sem).abs().max():.4f}".replace(".", ",")
    for texto in (dec, doc):
        for esperado in [br(n_s), br(n_p), br(mudou), br(len(j)), dmax, "49,4%", "180"]:
            assert esperado in texto, esperado
    assert "−3,8e-6" in dec and "−1,5e-5" in dec
    assert round(b["snowfall"].min() * 1e6, 1) == -3.8 and round(b["total_precipitation"].min() * 1e5, 1) == -1.5
    assert "## 15. Truncar" in dec and "com_neve" in dec
