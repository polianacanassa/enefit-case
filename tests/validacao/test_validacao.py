"""Testes do PR-03 com dados sintéticos (não dependem de data/)."""
import numpy as np
import pandas as pd
import pytest

from validacao.baseline import prever_lag, verificar_relogio
from validacao.formato import COLUNAS_SAIDA, para_formato_saida, validar_formato
from validacao.janelas import (
    Janela, janelas_crescentes, janelas_padrao, meses_cobertos, ultimo_alvo_disponivel,
)
from validacao.leitura import ler_alvo
from validacao.metricas import adicionar_erros, calcular_metricas

INICIO = pd.Timestamp("2022-01-01")


def alvo_sintetico(dias=60, segmentos=2, seed=0):
    rng = np.random.default_rng(seed)
    h = pd.date_range(INICIO, periods=dias * 24, freq="h")
    linhas = []
    for s in range(segmentos):
        for c in (0, 1):
            linhas.append(pd.DataFrame({
                "county": s, "is_business": 0, "product_type": 1, "is_consumption": c,
                "datetime": h, "target": rng.uniform(1, 100, len(h)),
            }))
    return pd.concat(linhas, ignore_index=True)


def precos_sinteticos(alvo):
    h = pd.DatetimeIndex(sorted(alvo["datetime"].unique()))
    return pd.DataFrame({"datetime": h, "preco_eur_mwh": 50.0 + np.arange(len(h)) % 24})


def test_ultimo_alvo_disponivel_e_d_menos_2():
    assert ultimo_alvo_disponivel(pd.Timestamp("2022-06-10 13:00")) == pd.Timestamp("2022-06-08")


def test_janelas_crescentes_sem_sobreposicao_e_ordenadas():
    js = janelas_crescentes(["2022-04-01", "2022-06-01"], "2022-07-31")
    assert (js[0].inicio, js[0].fim) == (pd.Timestamp("2022-04-01"), pd.Timestamp("2022-05-31"))
    assert (js[1].inicio, js[1].fim) == (pd.Timestamp("2022-06-01"), pd.Timestamp("2022-07-31"))
    with pytest.raises(ValueError):
        janelas_crescentes(["2022-06-01", "2022-04-01"], "2022-07-31")


def test_fim_treino_cresce_de_janela_em_janela():
    fins = [j.fim_treino() for j in janelas_padrao()]
    assert fins == sorted(fins) and len(set(fins)) == len(fins)


def test_janelas_padrao_cobrem_abril_a_setembro():
    assert {4, 5, 6, 7, 8, 9} <= meses_cobertos(janelas_padrao())


@pytest.mark.parametrize("lag", [168, 48])
def test_nenhuma_previsao_usa_alvo_posterior_a_d_menos_2(lag):
    alvo = alvo_sintetico()
    js = janelas_crescentes(["2022-01-20", "2022-02-10"], "2022-02-28")
    prev = prever_lag(alvo, js, lag)
    assert len(prev) > 0
    limite = prev["datetime"].dt.normalize().map(ultimo_alvo_disponivel)
    assert (prev["data_alvo_usada"] <= limite).all()
    # a fonte realmente tem a data e a hora esperadas
    assert (prev["data_alvo_usada"] == (prev["datetime"] - pd.Timedelta(hours=lag)).dt.normalize()).all()


@pytest.mark.parametrize("lag", [168, 48])
def test_previsao_de_D_nao_muda_se_o_alvo_de_d_menos_1_em_diante_mudar(lag):
    """Teste de intrusão: estraga todo alvo de D-1 em diante e a previsão de D tem de ficar igual."""
    alvo = alvo_sintetico()
    dia = pd.Timestamp("2022-02-01")
    j = [Janela("J", dia, dia)]
    original = prever_lag(alvo, j, lag).drop(columns="real_kwh")
    estragado = alvo.copy()
    posterior = estragado["datetime"].dt.normalize() >= dia - pd.Timedelta(days=1)
    estragado.loc[posterior, "target"] = 1e9
    # só o `real_kwh` do dia D muda; a previsão depende só do alvo até D-2
    novo = prever_lag(estragado, j, lag).drop(columns="real_kwh")
    pd.testing.assert_frame_equal(original, novo)


def test_lag_menor_que_48h_e_vazamento():
    with pytest.raises(ValueError, match="vazamento"):
        prever_lag(alvo_sintetico(), [Janela("J", INICIO + pd.Timedelta(days=10), INICIO + pd.Timedelta(days=11))], 24)


def test_verificar_relogio_pega_fonte_de_d_menos_1():
    df = pd.DataFrame({"datetime": [pd.Timestamp("2022-02-10 05:00")], "data_alvo_usada": [pd.Timestamp("2022-02-09")]})
    with pytest.raises(ValueError):
        verificar_relogio(df)


def test_baseline_pega_o_valor_certo():
    alvo = alvo_sintetico()
    t = pd.Timestamp("2022-02-01 10:00")
    prev = prever_lag(alvo, [Janela("J", t.normalize(), t.normalize())], 168)
    linha = prev[(prev.county == 0) & (prev.is_consumption == 1) & (prev.datetime == t)].iloc[0]
    fonte = alvo[(alvo.county == 0) & (alvo.is_consumption == 1) & (alvo.datetime == t - pd.Timedelta(hours=168))]
    assert linha.previsto_kwh == fonte.target.iloc[0]


def test_sem_fonte_fica_de_fora():
    alvo = alvo_sintetico(dias=10)
    prev = prever_lag(alvo, [Janela("J", INICIO, INICIO + pd.Timedelta(days=9))], 168)
    assert prev["datetime"].min() >= INICIO + pd.Timedelta(days=7)


def test_erro_em_euros_e_kwh_vezes_preco_por_mil():
    prev = pd.DataFrame({
        "county": [0], "is_business": [0], "product_type": [1], "is_consumption": [1],
        "datetime": [pd.Timestamp("2022-02-01 10:00")], "janela": ["J"], "real_kwh": [100.0], "previsto_kwh": [80.0],
    })
    precos = pd.DataFrame({"datetime": [pd.Timestamp("2022-02-01 10:00")], "preco_eur_mwh": [200.0]})
    r = adicionar_erros(prev, precos).iloc[0]
    assert r.erro_kwh == -20.0
    assert r.erro_eur == pytest.approx(20 * 200 / 1000)


def test_metricas_geral_por_consumo_e_segmento_e_reproduziveis():
    alvo = alvo_sintetico()
    js = janelas_crescentes(["2022-01-20", "2022-02-10"], "2022-02-28")

    def roda():
        return calcular_metricas(adicionar_erros(prever_lag(alvo, js, 168), precos_sinteticos(alvo)))

    m1, m2 = roda(), roda()
    assert set(m1) == {"geral", "por_is_consumption", "por_segmento", "por_janela"}
    for k in m1:
        pd.testing.assert_frame_equal(m1[k], m2[k])
    assert len(m1["por_segmento"]) == 4 and len(m1["por_is_consumption"]) == 2
    # a soma ponderada dos MAE por segmento é o MAE geral
    seg = m1["por_segmento"]
    assert (seg.n * seg.mae_kwh).sum() / seg.n.sum() == pytest.approx(m1["geral"].mae_kwh.iloc[0])


def saida_valida():
    alvo = alvo_sintetico()
    js = janelas_crescentes(["2022-01-20"], "2022-02-10")
    return para_formato_saida(adicionar_erros(prever_lag(alvo, js, 168), precos_sinteticos(alvo)))


def test_formato_de_saida_e_validado():
    s = saida_valida()
    assert list(s.columns) == COLUNAS_SAIDA == [
        "data", "hora", "condado", "is_business", "product_type", "is_consumption",
        "previsto_kwh", "real_kwh", "erro_kwh", "preco_eur_mwh", "erro_eur",
    ]
    validar_formato(s)


def test_formato_ida_e_volta_no_parquet(tmp_path):
    from validacao.formato import gravar
    s = saida_valida()
    gravar(s, str(tmp_path / "p.parquet"))
    lido = pd.read_parquet(tmp_path / "p.parquet")
    validar_formato(lido)
    pd.testing.assert_frame_equal(s, lido)


@pytest.mark.parametrize("estraga", [
    lambda s: s.drop(columns="erro_eur"),
    lambda s: s[list(reversed(s.columns))],
    lambda s: s.assign(hora=s.hora + 24),
    lambda s: s.assign(erro_kwh=s.erro_kwh + 1),
    lambda s: s.assign(erro_eur=s.erro_eur * 2),
    lambda s: s.assign(previsto_kwh=s.previsto_kwh.astype("float64").where(s.index > 0)),
    lambda s: s.assign(is_consumption=s.is_consumption + 2),
    lambda s: pd.concat([s, s.iloc[:1]], ignore_index=True),
    lambda s: s.assign(data=s.data + pd.Timedelta(hours=3)),
    lambda s: s.assign(hora=s.hora.astype(float)),
])
def test_formato_rejeita_arquivo_fora_do_padrao(estraga):
    with pytest.raises(ValueError):
        validar_formato(estraga(saida_valida()))


def test_leitura_descarta_alvos_nulos(tmp_path):
    p = tmp_path / "train.csv"
    p.write_text(
        "county,is_business,product_type,target,is_consumption,datetime,data_block_id,row_id,prediction_unit_id\n"
        "0,0,1,1.5,0,2022-03-27 02:00:00,0,0,0\n"
        "0,0,1,,0,2022-03-27 03:00:00,0,1,0\n"
        "0,0,1,2.5,1,2022-03-27 02:00:00,0,2,0\n"
    )
    df = ler_alvo(str(p))
    assert len(df) == 2 and df["target"].notna().all()
    assert list(df.columns) == ["county", "is_business", "product_type", "is_consumption", "datetime", "target"]


def test_sem_preco_o_erro_em_euros_fica_nulo_e_o_formato_aceita():
    alvo = alvo_sintetico()
    js = janelas_crescentes(["2022-01-20"], "2022-02-10")
    p = precos_sinteticos(alvo)
    precos = p[p["datetime"] < pd.Timestamp("2022-02-10 18:00")]  # últimas horas da janela sem preço
    s = para_formato_saida(adicionar_erros(prever_lag(alvo, js, 168), precos))
    assert s["erro_eur"].isna().sum() > 0
    validar_formato(s)


def test_data_alvo_usada_e_a_data_da_linha_que_deu_o_valor():
    """Auditoria independente: acha a linha-fonte pelo valor (únicos, aleatórios) e compara a data."""
    alvo = alvo_sintetico()
    prev = prever_lag(alvo, [Janela("J", pd.Timestamp("2022-02-01"), pd.Timestamp("2022-02-03"))], 168)
    achado = prev.merge(
        alvo.rename(columns={"datetime": "dt_fonte", "target": "previsto_kwh"}),
        on=["county", "is_business", "product_type", "is_consumption", "previsto_kwh"],
    )
    assert len(achado) == len(prev)
    assert (achado["dt_fonte"].dt.normalize() == achado["data_alvo_usada"]).all()
    assert (achado["datetime"] - achado["dt_fonte"] == pd.Timedelta(hours=168)).all()


def test_formato_rejeita_linhas_fora_de_ordem():
    s = saida_valida()
    with pytest.raises(ValueError, match="fora de ordem"):
        validar_formato(s.iloc[::-1].reset_index(drop=True))


def test_formato_aceita_subconjunto_ordenado_com_indice_que_nao_comeca_em_zero():
    validar_formato(saida_valida().iloc[5:])
    s = saida_valida()
    validar_formato(s[s["hora"] == 10])


def test_preco_negativo_da_erro_em_euros_negativo_e_o_formato_aceita():
    alvo = alvo_sintetico()
    js = janelas_crescentes(["2022-01-20"], "2022-02-10")
    p = precos_sinteticos(alvo)
    p["preco_eur_mwh"] = -5.0
    s = para_formato_saida(adicionar_erros(prever_lag(alvo, js, 168), p))
    assert (s["erro_eur"] * s["erro_kwh"].abs() <= 0).all() and (s["erro_eur"] < 0).any()
    validar_formato(s)


def test_custo_sem_pico_exclui_a_hora_de_4000():
    prev = pd.DataFrame({
        "county": [0, 0], "is_business": [0, 0], "product_type": [1, 1], "is_consumption": [1, 1],
        "datetime": pd.to_datetime(["2022-08-17 18:00", "2022-08-17 19:00"]), "janela": ["J", "J"],
        "real_kwh": [100.0, 100.0], "previsto_kwh": [90.0, 90.0],
    })
    precos = pd.DataFrame({"datetime": prev["datetime"], "preco_eur_mwh": [4000.0, 100.0]})
    g = calcular_metricas(adicionar_erros(prev, precos))["geral"].iloc[0]
    assert g.erro_eur_total == pytest.approx(10 * 4000 / 1000 + 10 * 100 / 1000)
    assert g.erro_eur_total_sem_pico == pytest.approx(10 * 100 / 1000)


def test_leitura_rejeita_nulo_fora_da_troca_de_horario(tmp_path):
    p = tmp_path / "train.csv"
    p.write_text(
        "county,is_business,product_type,target,is_consumption,datetime,data_block_id,row_id,prediction_unit_id\n"
        "0,0,1,,0,2022-03-28 03:00:00,0,0,0\n"  # segunda-feira: não é dia de troca
    )
    with pytest.raises(ValueError, match="fora das 03h"):
        ler_alvo(str(p))
    p.write_text(
        "county,is_business,product_type,target,is_consumption,datetime,data_block_id,row_id,prediction_unit_id\n"
        "0,0,1,,0,2022-03-27 05:00:00,0,0,0\n"  # dia de troca, mas hora errada
    )
    with pytest.raises(ValueError, match="fora das 03h"):
        ler_alvo(str(p))


def test_rodar_registra_cobertura_e_janelas_vencidas():
    from validacao.executar import rodar
    alvo = alvo_sintetico()
    js = janelas_crescentes(["2022-01-20", "2022-02-10"], "2022-02-28")
    r = rodar(alvo, precos_sinteticos(alvo), js)
    assert r["n_alvo_nas_janelas"] == sum(len(j.dias()) * 24 * 4 for j in js)
    for lag, c in r["cobertura"].items():
        assert c["n_previstas"] + c["n_sem_previsao"] == r["n_alvo_nas_janelas"]
    assert set(r["janelas_vencidas"]) == {168, 48} and sum(r["janelas_vencidas"].values()) <= len(js)
    assert r["melhor_lag_horas"] in (168, 48)


def test_prever_lag_rejeita_alvo_com_chave_duplicada():
    alvo = alvo_sintetico()
    duplicado = pd.concat([alvo, alvo.iloc[:5]], ignore_index=True)
    with pytest.raises(ValueError, match="duplicado"):
        prever_lag(duplicado, [Janela("J", pd.Timestamp("2022-02-01"), pd.Timestamp("2022-02-02"))], 168)


def test_janelas_rejeitam_fim_dados_antes_do_ultimo_corte():
    with pytest.raises(ValueError, match="janela vazia"):
        janelas_crescentes(["2022-04-01", "2022-06-01"], "2022-05-15")
    assert janelas_crescentes(["2022-04-01"], "2022-04-01")[0].dias().size == 1


def test_leitura_aceita_nulos_nas_03h_dos_dias_de_troca_de_marco_e_de_outubro(tmp_path):
    cab = "county,is_business,product_type,target,is_consumption,datetime,data_block_id,row_id,prediction_unit_id\n"
    p = tmp_path / "train.csv"
    p.write_text(cab + "0,0,1,,0,2022-10-30 03:00:00,0,0,0\n0,0,1,,0,2023-03-26 03:00:00,0,1,0\n0,0,1,1.0,0,2022-10-30 02:00:00,0,2,0\n")
    assert len(ler_alvo(str(p))) == 1
    p.write_text(cab + "0,0,1,,0,2022-10-23 03:00:00,0,0,0\n")  # domingo anterior ao último de outubro
    with pytest.raises(ValueError, match="fora das 03h"):
        ler_alvo(str(p))


def test_escolha_do_lag_usa_so_as_primeiras_janelas_e_avalia_nas_demais():
    from validacao.executar import rodar
    alvo = alvo_sintetico(dias=90)
    js = janelas_crescentes(["2022-01-20", "2022-02-10", "2022-03-01", "2022-03-20"], "2022-03-31")
    r = rodar(alvo, precos_sinteticos(alvo), js)
    assert r["janelas_escolha"] == ["J1", "J2"] and r["janelas_avaliacao"] == ["J3", "J4"]
    assert r["melhor_lag_horas"] == min(r["mae_escolha"], key=lambda k: (r["mae_escolha"][k], k))
    uma = rodar(alvo, precos_sinteticos(alvo), js[:1])
    assert uma["janelas_escolha"] == uma["janelas_avaliacao"] == ["J1"]
