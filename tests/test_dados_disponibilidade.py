"""Prova que `disponivel_para(D)` só devolve o que existia às 11h de D-1.

Dois tipos de prova:
1. Fronteira: a última linha aceita e a primeira recusada de cada base.
2. Invariância: trocar por lixo (ou apagar) tudo o que vem depois do corte não muda a saída. Se a função lesse
   qualquer informação posterior, a saída mudaria.
"""
import numpy as np
import pandas as pd
import pytest

from dados import disponibilidade as disp
from dados.fuso import rotulo_para_local

D = pd.Timestamp("2022-06-10")
CORTE = pd.Timestamp("2022-06-09 11:00")  # 11h de D-1


def _bases(inicio="2022-06-01", fim="2022-06-14"):
    """Bases sintéticas de `inicio` a `fim` (rodadas diárias às 02h, histórico com rótulo UTC+3 e hora local)."""
    dias = pd.date_range(inicio, fim, freq="D")
    horas = pd.date_range(inicio, pd.Timestamp(fim) + pd.Timedelta(hours=23), freq="h")
    alvo = pd.DataFrame({"prediction_unit_id": 0, "datetime": horas, "target": 1.0})
    cliente = pd.DataFrame({"county": 0, "date": dias, "installed_capacity": 1.0})
    precos = pd.DataFrame({"forecast_date": horas, "origin_date": horas - pd.Timedelta(days=1), "euros_per_mwh": 1.0})
    gas = pd.DataFrame({"forecast_date": dias, "origin_date": dias - pd.Timedelta(days=1), "lowest_price_per_mwh": 1.0})
    historico = pd.DataFrame({"county": 0, "datetime_rotulo": horas, "temperature": 1.0})
    historico["datetime"] = rotulo_para_local(historico["datetime_rotulo"])
    linhas = []
    for o in pd.date_range(pd.Timestamp(inicio) + pd.Timedelta(days=4, hours=2), pd.Timestamp(fim) - pd.Timedelta(days=1, hours=-2), freq="D"):
        f = pd.date_range(o + pd.Timedelta(hours=1), periods=48, freq="h")
        linhas.append(pd.DataFrame({"county": 0, "origin_datetime": o, "hours_ahead": range(1, 49),
                                    "forecast_datetime": f, "temperature": 1.0}))
    previsao = pd.concat(linhas, ignore_index=True)
    calendario = pd.DataFrame({"data": dias, "feriado": False})
    neve = pd.DataFrame({"county": 0, "dia": dias, "neve_acumulada_cm": 0.0})
    return {"alvo": alvo, "cliente": cliente, "precos": precos, "gas": gas, "historico": historico,
            "previsao": previsao, "calendario": calendario, "neve": neve}


def test_corte_e_11h_de_d_menos_1():
    assert disp.corte(D) == CORTE


def test_alvo_vai_ate_as_23h_de_d_menos_2():
    s = disp.disponivel_para(D, _bases())["alvo"]
    assert s["datetime"].max() == pd.Timestamp("2022-06-08 23:00")


def test_cliente_foto_de_d_menos_2():
    s = disp.disponivel_para(D, _bases())["cliente"]
    assert s["date"].max() == pd.Timestamp("2022-06-08")


def test_precos_vao_ate_as_23h_de_d_menos_1_pelo_rotulo_original():
    s = disp.disponivel_para(D, _bases())["precos"]
    assert s["forecast_date"].max() == pd.Timestamp("2022-06-09 23:00")
    assert s["origin_date"].max() == pd.Timestamp("2022-06-08 23:00")  # publicados em D-2


def test_gas_vai_ate_d_menos_1():
    s = disp.disponivel_para(D, _bases())["gas"]
    assert s["forecast_date"].max() == pd.Timestamp("2022-06-09")
    assert s["origin_date"].max() == pd.Timestamp("2022-06-08")


def test_historico_vai_ate_as_10h_de_d_menos_1_inclusive_no_verao():
    # verão: hora local = rótulo
    s = disp.disponivel_para(D, _bases())["historico"]
    assert s["datetime"].max() == pd.Timestamp("2022-06-09 10:00")
    assert pd.Timestamp("2022-06-09 11:00") not in set(s["datetime"])


def test_previsao_so_da_rodada_de_d_menos_1_e_so_o_dia_d():
    s = disp.disponivel_para(D, _bases())["previsao"]
    assert (s["origin_datetime"] == pd.Timestamp("2022-06-09 02:00")).all()
    assert (s["forecast_datetime"].dt.normalize() == D).all()
    assert s["hours_ahead"].between(22, 45).all() and len(s) == 24
    assert s["origin_datetime"].max() <= CORTE


def test_calendario_e_neve_ate_d():
    s = disp.disponivel_para(D, _bases())
    assert s["calendario"]["data"].max() == D and s["neve"]["dia"].max() == D


def _estraga_depois_do_corte(bases, dia):
    """Troca por lixo os valores de tudo que está depois do que `dia` pode ver."""
    dia = pd.Timestamp(dia)
    b = {k: v.copy() for k, v in bases.items()}
    b["alvo"].loc[b["alvo"].datetime >= dia - pd.Timedelta(days=1), "target"] = 1e9
    b["cliente"].loc[b["cliente"].date > dia - pd.Timedelta(days=2), "installed_capacity"] = 1e9
    b["precos"].loc[b["precos"].forecast_date >= dia, "euros_per_mwh"] = 1e9
    b["gas"].loc[b["gas"].forecast_date >= dia, "lowest_price_per_mwh"] = 1e9
    b["historico"].loc[b["historico"].datetime_rotulo > disp.ultimo_rotulo_historico(dia), "temperature"] = 1e9
    # só a rodada de D-1 pode ser vista; as outras (de D-2 e anteriores, e a de D) viram lixo
    p = b["previsao"]
    p.loc[p.origin_datetime.dt.normalize() != dia - pd.Timedelta(days=1), "temperature"] = 1e9
    b["calendario"].loc[b["calendario"].data > dia, "feriado"] = True
    b["neve"].loc[b["neve"].dia > dia, "neve_acumulada_cm"] = 1e9
    return b


# dois dias, para que a prova não dependa do verão (quando hora local = rótulo): junho e janeiro
CASOS_INVARIANCIA = [("2022-06-10", "2022-06-01", "2022-06-14"), ("2022-01-15", "2022-01-01", "2022-01-25")]
BASES_DA_FUNCAO = ["alvo", "cliente", "precos", "gas", "historico", "previsao", "calendario", "neve"]


@pytest.mark.parametrize("base", BASES_DA_FUNCAO)
@pytest.mark.parametrize("dia,inicio,fim", CASOS_INVARIANCIA)
def test_trocar_o_futuro_por_lixo_nao_muda_a_saida(base, dia, inicio, fim):
    bases = _bases(inicio, fim)
    limpo = disp.disponivel_para(dia, bases)[base]
    estragado = disp.disponivel_para(dia, _estraga_depois_do_corte(bases, dia))[base]
    assert len(limpo) > 0
    pd.testing.assert_frame_equal(limpo.reset_index(drop=True), estragado.reset_index(drop=True))


@pytest.mark.parametrize("dia,inicio,fim", CASOS_INVARIANCIA)
def test_o_lixo_so_aparece_se_a_funcao_vazar(dia, inicio, fim):
    """Controle: o lixo existe nas bases estragadas, e a saída só o contém se a função deixar o futuro passar."""
    bases = _estraga_depois_do_corte(_bases(inicio, fim), dia)
    saida = disp.disponivel_para(dia, bases)
    for nome, col in (("alvo", "target"), ("cliente", "installed_capacity"), ("precos", "euros_per_mwh"),
                      ("gas", "lowest_price_per_mwh"), ("historico", "temperature"), ("previsao", "temperature"),
                      ("neve", "neve_acumulada_cm")):
        assert (bases[nome][col] == 1e9).any(), f"controle: a base {nome} não tem lixo"
        assert not (saida[nome][col] == 1e9).any(), f"a saída de {nome} contém dado posterior ao corte"


def test_apagar_o_futuro_nao_muda_a_saida():
    bases = _bases()
    completo = disp.disponivel_para(D, bases)
    cortado = {
        "alvo": bases["alvo"][bases["alvo"].datetime < D - pd.Timedelta(days=1)],
        "historico": bases["historico"][bases["historico"].datetime_rotulo <= disp.ultimo_rotulo_historico(D)],
        "precos": bases["precos"][bases["precos"].forecast_date < D],
        "previsao": bases["previsao"][bases["previsao"].origin_datetime <= CORTE],
    }
    sem_futuro = disp.disponivel_para(D, cortado)
    for k, v in cortado.items():
        pd.testing.assert_frame_equal(completo[k].reset_index(drop=True), sem_futuro[k].reset_index(drop=True))


@pytest.mark.parametrize("dia", pd.date_range("2022-06-06", "2022-06-14", freq="D"))
def test_nenhuma_base_passa_do_limite_em_nenhum_dia(dia):
    s = disp.disponivel_para(dia, _bases())
    corte = disp.corte(dia)
    assert s["alvo"]["datetime"].max() < corte.normalize()
    assert s["historico"]["datetime"].max() <= corte - pd.Timedelta(hours=1)
    assert s["precos"]["origin_date"].max() < corte.normalize()
    assert s["previsao"]["origin_datetime"].max() <= corte


def test_selecao_da_previsao_em_dias_de_troca_de_horario():
    # outono: a rodada de D-1 tem 25 linhas em D (03h repetida); primavera: 23 (sem 03h).
    def rodada(o, horas):
        return pd.DataFrame({"origin_datetime": pd.Timestamp(o), "hours_ahead": range(len(horas)),
                             "forecast_datetime": pd.to_datetime(horas)})
    outono = rodada("2022-10-29 02:00", ["2022-10-30 02:00", "2022-10-30 03:00", "2022-10-30 03:00", "2022-10-30 04:00"])
    antiga = rodada("2022-10-28 02:00", ["2022-10-30 02:00"])
    s = disp.disponivel_para("2022-10-30", {"previsao": pd.concat([outono, antiga])})["previsao"]
    assert len(s) == 4 and (s["origin_datetime"] == pd.Timestamp("2022-10-29 02:00")).all()


# ---- histórico: a disponibilidade é definida pelo rótulo bruto (data_block_id), não pela hora local ----

def _historico_com_rotulo(inicio, fim):
    rotulos = pd.date_range(inicio, fim, freq="h")
    h = pd.DataFrame({"datetime_rotulo": rotulos, "temperature": 1.0})
    h["datetime"] = rotulo_para_local(h["datetime_rotulo"])
    return h


def _historico_vaza(dia, saida):
    """True se a saída tem alguma linha cujo rótulo é posterior a D-1 10h (ainda não publicada às 11h de D-1)."""
    return bool((saida["datetime_rotulo"] > pd.Timestamp(dia).normalize() - pd.Timedelta(hours=14)).any())


def _historico_perde(dia, h, saida):
    """True se faltam linhas cujo rótulo é de D-1 10h ou antes."""
    return len(saida) != int((h["datetime_rotulo"] <= pd.Timestamp(dia).normalize() - pd.Timedelta(hours=14)).sum())


# inverno, verão, e os dias em volta das duas trocas de horário
DIAS_HISTORICO = ["2022-01-15", "2022-06-10", "2022-03-27", "2022-03-28", "2022-10-30", "2022-10-31", "2022-11-15"]


@pytest.mark.parametrize("dia", DIAS_HISTORICO)
def test_historico_corta_pelo_rotulo_e_nao_pela_hora_local(dia):
    h = _historico_com_rotulo("2022-01-01", "2022-12-01")
    saida = disp.disponivel_para(dia, {"historico": h})["historico"]
    assert not _historico_vaza(dia, saida) and not _historico_perde(dia, h, saida)
    assert saida["datetime_rotulo"].max() == pd.Timestamp(dia) - pd.Timedelta(hours=14)  # D-1 10:00


def test_no_inverno_o_ultimo_horario_local_e_9h_de_d_menos_1():
    h = _historico_com_rotulo("2022-01-01", "2022-02-01")
    saida = disp.disponivel_para("2022-01-15", {"historico": h})["historico"]
    assert saida["datetime"].max() == pd.Timestamp("2022-01-14 09:00")
    assert saida["datetime_rotulo"].max() == pd.Timestamp("2022-01-14 10:00")
    assert disp.ultima_hora_historico(pd.Timestamp("2022-01-15")) == pd.Timestamp("2022-01-14 09:00")
    assert disp.ultima_hora_historico(pd.Timestamp("2022-06-15")) == pd.Timestamp("2022-06-14 10:00")


def test_os_testes_detectam_o_vazamento_de_uma_hora_no_inverno():
    """Reprodutível: uma versão que corta a hora local em D-1 10h (o erro do primeiro PR) é reprovada pelo mesmo critério."""
    def vazando(dia, bases):
        h = bases["historico"]
        return {"historico": h[h["datetime"] <= pd.Timestamp(dia) - pd.Timedelta(hours=14)]}

    h = _historico_com_rotulo("2022-01-01", "2022-02-01")
    errada = vazando("2022-01-15", {"historico": h})["historico"]
    assert _historico_vaza("2022-01-15", errada)  # o critério pega o erro
    certa = disp.disponivel_para("2022-01-15", {"historico": h})["historico"]
    assert not _historico_vaza("2022-01-15", certa)
    # no verão as duas coincidem, que é o motivo de o teste de junho não ter pego o problema
    verao = vazando("2022-06-15", {"historico": _historico_com_rotulo("2022-06-01", "2022-07-01")})["historico"]
    assert not _historico_vaza("2022-06-15", verao)


def test_os_testes_detectam_preco_de_d_entrando():
    b = _bases()
    certa = disp.disponivel_para(D, b)["precos"]
    errada = b["precos"][b["precos"]["forecast_date"] < D + pd.Timedelta(days=1)]
    assert certa["forecast_date"].max() < D <= errada["forecast_date"].max()
