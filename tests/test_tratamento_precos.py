import pandas as pd
import pytest

from enefit.tratamento_precos import alinhar_precos_hora_local, verificar_premissa


def _precos(horas, bloco=1):
    ts = pd.to_datetime(list(horas))
    return pd.DataFrame({
        "forecast_date": ts,
        "euros_per_mwh": range(len(ts)),
        "origin_date": ts - pd.Timedelta(days=1),
        "data_block_id": bloco,
    })


def test_soma_uma_hora():
    df = _precos(pd.date_range("2022-01-10 00:00", periods=24, freq="h"))
    out = alinhar_precos_hora_local(df)
    assert (out.datetime_local - out.forecast_date == pd.Timedelta(hours=1)).all()
    assert (out.origin_local - out.origin_date == pd.Timedelta(hours=1)).all()
    assert not out.hora_troca.any()


def test_ultima_hora_do_dia_vira_meia_noite_do_dia_seguinte():
    df = _precos(["2022-01-10 23:00"])
    out = alinhar_precos_hora_local(df)
    assert out.datetime_local.iloc[0] == pd.Timestamp("2022-01-11 00:00")


def test_nao_altera_colunas_originais_nem_a_entrada():
    df = _precos(pd.date_range("2022-01-10 00:00", periods=3, freq="h"))
    copia = df.copy()
    out = alinhar_precos_hora_local(df)
    pd.testing.assert_frame_equal(df, copia)
    pd.testing.assert_frame_equal(out[df.columns], copia)  # forecast_date, origin_date e data_block_id intactos


def test_primavera_lacuna_das_02h_vira_lacuna_das_03h_locais():
    horas = [h for h in pd.date_range("2022-03-27 00:00", periods=24, freq="h") if h.hour != 2]
    out = alinhar_precos_hora_local(_precos(horas))
    assert len(out) == 23
    assert pd.Timestamp("2022-03-27 03:00") not in set(out.datetime_local)  # hora local inexistente
    assert pd.Timestamp("2022-03-27 02:00") in set(out.datetime_local)
    assert not out.hora_troca.any()


def test_outono_hora_ambigua_e_marcada():
    out = alinhar_precos_hora_local(_precos(pd.date_range("2022-10-30 00:00", periods=24, freq="h")))
    assert out.hora_troca.sum() == 1
    assert out[out.hora_troca].datetime_local.iloc[0] == pd.Timestamp("2022-10-30 03:00")


def test_premissa_aceita_lacuna_das_02h_no_ultimo_domingo_de_marco():
    horas = [h for h in pd.date_range("2023-03-26 00:00", periods=24, freq="h") if h.hour != 2]
    assert verificar_premissa(_precos(horas)) == [pd.Timestamp("2023-03-26 02:00")]


def test_premissa_rejeita_lacuna_das_03h():
    horas = [h for h in pd.date_range("2022-03-27 00:00", periods=24, freq="h") if h.hour != 3]
    with pytest.raises(ValueError, match="fora do padrão"):
        alinhar_precos_hora_local(_precos(horas))


def test_premissa_rejeita_lacuna_em_outro_dia():
    horas = [h for h in pd.date_range("2022-05-10 00:00", periods=24, freq="h") if h.hour != 2]
    with pytest.raises(ValueError):
        verificar_premissa(_precos(horas))


def test_premissa_rejeita_duplicata_e_coluna_faltante():
    df = _precos(["2022-01-10 00:00", "2022-01-10 00:00"])
    with pytest.raises(ValueError, match="duplicado"):
        verificar_premissa(df)
    with pytest.raises(ValueError, match="colunas"):
        verificar_premissa(df.drop(columns="data_block_id"))


def test_disponibilidade_segue_o_bloco_original():
    """23:00 do bloco D vira 00:00 do dia D+1, mas o bloco (publicação) continua o do dia D."""
    df = _precos(["2022-01-10 22:00", "2022-01-10 23:00"], bloco=7)
    out = alinhar_precos_hora_local(df)
    assert out.iloc[-1].datetime_local.normalize() == pd.Timestamp("2022-01-11")
    assert (out.data_block_id == 7).all()
