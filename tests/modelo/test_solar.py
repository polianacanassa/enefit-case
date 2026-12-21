import pandas as pd

from modelo import solar


def test_elevacao_do_sol_e_maior_ao_meio_dia_do_verao_que_a_meia_noite_e_no_inverno():
    horas = pd.Series(pd.to_datetime(["2022-06-21 13:00", "2022-06-21 00:00", "2022-12-21 13:00"]))
    e = solar.elevacao_solar(horas)
    assert e[0] > 45 and e[1] < 5 and e[2] < 10 and e[0] > e[2]


def test_duracao_do_dia_no_solsticio():
    d = solar.duracao_do_dia(pd.Series(pd.to_datetime(["2022-06-21", "2022-12-21"])))
    assert 18 < d[0] < 19.5 and 5 < d[1] < 6.5


def test_elevacao_aceita_as_horas_da_troca_de_horario():
    horas = pd.Series(pd.to_datetime(["2022-03-27 03:00", "2022-10-30 03:00"]))
    assert solar.elevacao_solar(horas).shape == (2,)
