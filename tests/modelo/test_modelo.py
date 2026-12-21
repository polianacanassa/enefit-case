"""Interface `treinar()` / `prever(D)`, erro em euros e reprodutibilidade, em bases sintéticas."""
import numpy as np
import pandas as pd
import pytest

from dados.disponibilidade import disponivel_para
from modelo import avaliar, modelo as mod
from validacao.formato import COLUNAS_SAIDA, validar_formato

from conftest import DIA_DE_TROCA

PEQUENO = {"num_threads": 1, "min_child_samples": 5, "num_leaves": 7}
D = pd.Timestamp("2022-04-05")


@pytest.fixture(scope="module")
def treinado(bases):
    return mod.treinar_de_bases(bases, ate=D - pd.Timedelta(days=2), parametros=PEQUENO, n_arvores=15)


def test_prever_devolve_o_formato_da_linha_de_base(bases, treinado):
    p = mod.prever(D, treinado, bases)
    assert list(p.columns) == COLUNAS_SAIDA
    validar_formato(p)
    assert (p["data"] == D).all() and len(p) == 2 * 2 * 24  # 2 segmentos × consumo/produção × 24 h
    assert (p["previsto_kwh"] >= 0).all()


def test_prever_no_dia_de_troca_nao_tem_a_hora_das_03h(bases):
    m = mod.treinar_de_bases(bases, ate=DIA_DE_TROCA - pd.Timedelta(days=2), parametros=PEQUENO, n_arvores=5)
    p = mod.prever(DIA_DE_TROCA, m, bases)
    validar_formato(p)
    assert not (p["hora"] == 3).any() and len(p) == 2 * 2 * 23


def test_erro_em_euros_e_o_erro_em_kwh_vezes_o_preco_do_dia_seguinte_por_mil(bases, treinado):
    p = mod.prever(D, treinado, bases)
    esperado = p["erro_kwh"].abs() * p["preco_eur_mwh"] / 1000
    np.testing.assert_allclose(p["erro_eur"], esperado, rtol=1e-12)
    preco = bases["precos"].set_index("datetime")["preco_eur_mwh"]
    horas = D + pd.to_timedelta(p["hora"], unit="h")
    np.testing.assert_allclose(p["preco_eur_mwh"], preco.loc[horas].to_numpy())


def test_o_preco_nao_altera_a_previsao(bases, treinado):
    """O preço só entra na avaliação: trocar os preços muda o erro em euros e não muda a previsão."""
    a = mod.prever(D, treinado, bases)
    b = mod.prever(D, treinado, {**bases, "precos": bases["precos"].assign(preco_eur_mwh=lambda d: d["preco_eur_mwh"] * 7)})
    pd.testing.assert_series_equal(a["previsto_kwh"], b["previsto_kwh"])
    assert not a["erro_eur"].equals(b["erro_eur"])
    assert "precos" not in treinado.colunas and not any("preco" in c for c in treinado.colunas)


def test_modelo_treinado_depois_de_d_menos_2_e_recusado(bases):
    m = mod.treinar_de_bases(bases, ate=D - pd.Timedelta(days=1), parametros=PEQUENO, n_arvores=3)
    with pytest.raises(ValueError, match="só vale alvo até"):
        mod.prever(D, m, bases)


def test_treinar_com_o_futuro_envenenado_nao_muda_a_previsao_de_d(bases):
    """O treino até D-2 não enxerga o alvo de D-1 em diante: trocá-lo por lixo não muda a previsão."""
    envenenado = {k: v.copy() for k, v in bases.items()}
    envenenado["alvo"].loc[envenenado["alvo"]["datetime"] >= D - pd.Timedelta(days=1), "target"] = 1e9
    fim = D - pd.Timedelta(days=2)
    a = mod.prever(D, mod.treinar_de_bases(bases, ate=fim, parametros=PEQUENO, n_arvores=10), bases)
    b = mod.prever(D, mod.treinar_de_bases(envenenado, ate=fim, parametros=PEQUENO, n_arvores=10), envenenado)
    np.testing.assert_array_equal(a["previsto_kwh"], b["previsto_kwh"])


def test_numeros_reproduziveis_com_semente_fixa(bases):
    fim = D - pd.Timedelta(days=2)
    a = mod.prever(D, mod.treinar_de_bases(bases, ate=fim, parametros=PEQUENO, n_arvores=10), bases)
    b = mod.prever(D, mod.treinar_de_bases(bases, ate=fim, parametros=PEQUENO, n_arvores=10), bases)
    np.testing.assert_array_equal(a["previsto_kwh"], b["previsto_kwh"])
    outra = mod.prever(D, mod.treinar_de_bases(bases, ate=fim, parametros={**PEQUENO, "seed": 1}, n_arvores=10), bases)
    assert not np.array_equal(a["previsto_kwh"], outra["previsto_kwh"])  # a semente de fato faz diferença


def test_o_modelo_aprende_a_produzir_perto_de_zero_a_noite(bases, treinado):
    p = mod.prever(D, treinado, bases)
    noite = p[(p["is_consumption"] == 0) & (p["hora"].isin([0, 1, 2, 22, 23]))]
    dia = p[(p["is_consumption"] == 0) & (p["hora"].isin([11, 12, 13]))]
    assert noite["previsto_kwh"].mean() < dia["previsto_kwh"].mean()


# --- contrato do PR-06: treinar(dados_dir, ate) com ate = D-2, e prever(D) ---------------------------------------

def _gravar_processado(bases, pasta):
    """Grava as bases sintéticas com os nomes de arquivo da saída de `src/dados/` (sem `data/` real)."""
    pasta.mkdir(exist_ok=True)
    bases["alvo"].assign(data_block_id=0, row_id=0, prediction_unit_id=0).to_parquet(pasta / "alvo.parquet")
    bases["cliente"].to_parquet(pasta / "cliente.parquet")
    bases["historico"].to_parquet(pasta / "historico_condado.parquet")
    bases["previsao"].to_parquet(pasta / "previsao_condado.parquet")
    bases["calendario"].to_parquet(pasta / "calendario.parquet")
    bases["neve"].to_parquet(pasta / "neve.parquet")
    bases["precos"].rename(columns={"datetime": "datetime_local", "preco_eur_mwh": "euros_per_mwh"}).to_parquet(
        pasta / "precos.parquet")


def test_treinar_le_o_diretorio_e_prever_d_usa_o_ultimo_modelo(bases, tmp_path):
    _gravar_processado(bases, tmp_path)
    m = mod.treinar(tmp_path, D - pd.Timedelta(days=2), parametros=PEQUENO, n_arvores=10)
    p = mod.prever(D)  # sem passar modelo nem bases
    validar_formato(p)
    pd.testing.assert_frame_equal(p, mod.prever(D, m, m.bases))


def test_treinar_exige_o_corte_ate(bases, tmp_path):
    _gravar_processado(bases, tmp_path)
    with pytest.raises(TypeError):
        mod.treinar(tmp_path)  # `ate` é obrigatório: não existe "treinar com tudo"


def test_o_treino_nunca_usa_alvo_posterior_ao_corte(bases, tmp_path):
    """Prova do corte: com `ate` = D-2, o que existe depois é lixo e o modelo sai idêntico; o último dia usado é `ate`."""
    ate = D - pd.Timedelta(days=2)
    limpo = tmp_path / "limpo"
    sujo = tmp_path / "sujo"
    _gravar_processado(bases, limpo)
    envenenadas = {**bases, "alvo": bases["alvo"].assign(
        target=lambda d: np.where(d["datetime"].dt.normalize() > ate, 1e9, d["target"]))}
    _gravar_processado(envenenadas, sujo)
    a = mod.treinar(limpo, ate, parametros=PEQUENO, n_arvores=10)
    b = mod.treinar(sujo, ate, parametros=PEQUENO, n_arvores=10)
    assert a.ultimo_dia_treino == b.ultimo_dia_treino == ate and a.n_treino == b.n_treino
    assert a.booster.model_to_string() == b.booster.model_to_string()
    # controle: um corte um dia depois enxerga o lixo e o modelo muda (sem isso a prova não provaria nada)
    c = mod.treinar(sujo, ate + pd.Timedelta(days=1), parametros=PEQUENO, n_arvores=10)
    assert c.booster.model_to_string() != a.booster.model_to_string()


def test_o_alvo_depois_do_corte_nem_chega_aos_atributos_do_treino(bases, monkeypatch):
    vistos = []
    original = mod.atributos.montar_atributos

    def espiao(b, grade, *args, **kw):
        vistos.append((b["alvo"]["datetime"].max(), grade["datetime"].max()))
        return original(b, grade, *args, **kw)

    monkeypatch.setattr(mod.atributos, "montar_atributos", espiao)
    ate = D - pd.Timedelta(days=2)
    mod.treinar_de_bases(bases, ate, parametros=PEQUENO, n_arvores=2)
    assert vistos and all(a.normalize() <= ate and g.normalize() <= ate for a, g in vistos)


def test_prever_recusa_corte_posterior_a_d_menos_2(bases):
    m = mod.treinar_de_bases(bases, D - pd.Timedelta(days=1), parametros=PEQUENO, n_arvores=2)
    with pytest.raises(ValueError, match="só vale alvo até"):
        mod.prever(D, m)
    mod.prever(D + pd.Timedelta(days=1), m)  # com ate = D'-2 o dia D' = D+1 é válido


def test_prever_sem_treinar_antes_falha_com_mensagem_clara(monkeypatch):
    monkeypatch.setattr(mod, "_ULTIMO", None)
    with pytest.raises(ValueError, match="nenhum modelo treinado"):
        mod.prever(D)


def test_avaliacao_em_janelas_e_igual_a_treinar_e_prever_dia_a_dia(bases):
    """O caminho em massa da avaliação (um treino por janela) dá o mesmo que `treinar(ate=D-2)` + `prever(D)`."""
    from validacao.janelas import Janela

    j = Janela("J", D, D + pd.Timedelta(days=1))
    massa = avaliar.avaliar_variante(bases, [j], parametros=PEQUENO, n_arvores=10)
    m = mod.treinar_de_bases(bases, j.fim_treino(), parametros=PEQUENO, n_arvores=10)
    for dia in j.dias():
        p = mod.prever(dia, m)
        chave = ["datetime", "county", "is_business", "product_type", "is_consumption"]
        p["datetime"] = p["data"] + pd.to_timedelta(p["hora"], unit="h")
        p = p.rename(columns={"condado": "county"})
        junto = massa.merge(p, on=chave, suffixes=("_massa", "_dia"))
        assert len(junto) == len(massa[massa["datetime"].dt.normalize() == dia])
        np.testing.assert_allclose(junto["previsto_kwh_massa"], junto["previsto_kwh_dia"], rtol=1e-5)


# --- achados 2 da verificação: grade da foto de D-2 e dia sem alvo ------------------------------------------------

def test_grade_so_tem_os_segmentos_da_foto_de_d_menos_2(bases):
    """Segmento visto em fotos antigas, mas ausente da foto de D-2, e segmento novo (só depois de D-2) ficam fora."""
    b = {k: v.copy() for k, v in bases.items()}
    d2 = D - pd.Timedelta(days=2)
    c = b["cliente"]
    c = c[~((c["county"] == 1) & (c["date"] == d2))]  # o segmento 1 some da foto de D-2 (mas está nas anteriores)
    novo = c[(c["county"] == 0) & (c["date"] == d2)].assign(county=7)  # um segmento novo só na foto de D-2... e em D-1
    b["cliente"] = pd.concat([c, novo.assign(date=d2 + pd.Timedelta(days=1))], ignore_index=True)
    g = mod.grade_do_dia(disponivel_para(D, {k: v for k, v in b.items() if k != "precos"}), D)
    assert set(g["county"]) == {0}  # só o segmento 0: o 1 saiu da foto de D-2 e o 7 só existe depois dela


def test_grade_sem_foto_de_d_menos_2_falha_com_mensagem_clara(bases):
    b = {**bases, "cliente": bases["cliente"][bases["cliente"]["date"] != D - pd.Timedelta(days=2)]}
    with pytest.raises(ValueError, match="sem foto do cliente"):
        mod.grade_do_dia(disponivel_para(D, {k: v for k, v in b.items() if k != "precos"}), D)


def test_prever_dia_sem_alvo_devolve_nulos_em_real_e_erro_e_o_formato_aceita(bases, treinado):
    """Produção: o alvo de D ainda não existe. real e erro ficam nulos (juntos), o resto vem preenchido."""
    sem_alvo = {**bases, "alvo": bases["alvo"][bases["alvo"]["datetime"].dt.normalize() < D]}
    p = mod.prever(D, treinado, sem_alvo)
    validar_formato(p)
    assert list(p.columns) == COLUNAS_SAIDA and len(p) == 2 * 2 * 24
    assert p["real_kwh"].isna().all() and p["erro_kwh"].isna().all() and p["erro_eur"].isna().all()
    assert p["previsto_kwh"].notna().all() and p["preco_eur_mwh"].notna().all()


def test_prever_dia_com_alvo_nao_tem_nulo_em_real_nem_erro(bases, treinado):
    p = mod.prever(D, treinado, bases)
    validar_formato(p)
    assert p[["previsto_kwh", "real_kwh", "erro_kwh", "erro_eur"]].notna().all().all()


def test_prever_com_e_sem_alvo_dao_a_mesma_previsao(bases, treinado):
    """O alvo de D só entra na coluna de comparação, nunca no que o modelo prevê."""
    sem_alvo = {**bases, "alvo": bases["alvo"][bases["alvo"]["datetime"].dt.normalize() < D]}
    pd.testing.assert_series_equal(mod.prever(D, treinado, bases)["previsto_kwh"],
                                   mod.prever(D, treinado, sem_alvo)["previsto_kwh"])


@pytest.mark.parametrize("coluna", ["real_kwh", "erro_kwh"])
def test_formato_recusa_nulo_so_em_um_dos_dois_campos(bases, treinado, coluna):
    p = mod.prever(D, treinado, bases)
    p.loc[0, coluna] = np.nan
    with pytest.raises(ValueError, match="só podem ser nulos juntos"):
        validar_formato(p)


def test_formato_continua_recusando_previsto_nulo_e_erro_errado(bases, treinado):
    p = mod.prever(D, treinado, bases)
    q = p.copy(); q.loc[0, "previsto_kwh"] = np.nan
    with pytest.raises(ValueError, match="previsto_kwh não aceita nulo"):
        validar_formato(q)
    q = p.copy(); q.loc[0, "erro_kwh"] += 1
    with pytest.raises(ValueError, match="erro_kwh deve ser"):
        validar_formato(q)
    q = p.copy(); q.loc[0, "erro_eur"] += 1
    with pytest.raises(ValueError, match="erro_eur deve ser"):
        validar_formato(q)
