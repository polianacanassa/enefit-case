"""Gera as figuras e os números calculados de `analises/negocio.md` a partir de `data/extraido/`.

Uso: python -I analises/gerar_analises.py <dir_dados> [dir_saida=analises]
- Lê `train.csv`, `client.csv` e `electricity_prices.csv`; grava `figuras/*.png` e `numeros_calculados.json` (só agregados, sem dados brutos).
- Os números de hipóteses (H04, H06, H08, H15, H16, H18, H20, H24) vêm de `numeros_das_hipoteses.py`: as figuras b, c e f leem os valores de lá (`valor`),
  e `tests/test_analises_numeros.py` confere cada um contra o arquivo de resultado e contra o texto de `negocio.md`. Números do texto fora de `NUMEROS` são citados à mão.
- Horas do alvo na hora local da Estônia; os preços ficam em CET/CEST e são alinhados com `enefit.tratamento_precos.alinhar_precos_hora_local` (+1 h, H27; falha se o arquivo não tiver a estrutura esperada).
"""
import json, sys, importlib.util
from pathlib import Path
import matplotlib, matplotlib.dates
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "src"))   # código do próprio repositório (tratamento de preços)
from enefit.tratamento_precos import alinhar_precos_hora_local
def _carrega(nome):
    spec = importlib.util.spec_from_file_location(nome, AQUI / f"{nome}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
calc = _carrega("calculos")
valor = _carrega("numeros_das_hipoteses").valor

AZUL, LARANJA, CINZA, VERDE = "#1f5fa8", "#d9822b", "#8c8c8c", "#2e8b57"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.alpha": 0.25, "figure.dpi": 110, "savefig.dpi": 160, "savefig.bbox": "tight"})

def salva(fig, nome, saida):
    fig.savefig(saida / "figuras" / nome); plt.close(fig)

def mes_label(idx):
    return [str(p) for p in idx]

def main(dados, saida):
    (saida / "figuras").mkdir(parents=True, exist_ok=True)
    tr = pd.read_csv(f"{dados}/train.csv", parse_dates=["datetime"])
    tr = tr[tr.target.notna()]                                      # 528 alvos nulos da troca de horário (H02)
    cl = pd.read_csv(f"{dados}/client.csv", parse_dates=["date"])
    pr = alinhar_precos_hora_local(pd.read_csv(f"{dados}/electricity_prices.csv", parse_dates=["forecast_date", "origin_date"]))
    pr["datetime"] = pr.datetime_local   # hora local da Estônia, sem fuso no valor
    N = {}

    # (a) produção sobre consumo e perfil horário de compra e venda
    rz = calc.razao_producao_consumo_mensal(tr)
    N["razao_producao_consumo_mai22"] = round(float(rz[pd.Period("2022-05")]), 4)
    N["razao_producao_consumo_mai23"] = round(float(rz[pd.Period("2023-05")]), 4)
    N["razao_producao_consumo_dez22"] = round(float(rz[pd.Period("2022-12")]), 4)
    N["razao_producao_consumo_pico_mes"] = str(rz.idxmax()); N["razao_producao_consumo_pico"] = round(float(rz.max()), 4)
    p22 = calc.perfil_horario_posicao_liquida(tr, "2022-05") / 1000
    p23 = calc.perfil_horario_posicao_liquida(tr, "2023-05") / 1000
    N["venda_media_meiodia_mwh_mai22"] = round(float(p22.loc[11:14].mean()), 2)
    N["venda_media_meiodia_mwh_mai23"] = round(float(p23.loc[11:14].mean()), 2)
    N["compra_media_noite_mwh_mai23"] = round(float(pd.concat([p23.loc[20:23], p23.loc[0:5]]).mean()), 2)
    N["dias_com_venda_meiodia_mai22"] = round(calc.fracao_dias_com_venda(tr, "2022-05"), 4)
    N["dias_com_venda_meiodia_mai23"] = round(calc.fracao_dias_com_venda(tr, "2023-05"), 4)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    ax[0].plot(mes_label(rz.index), rz.values * 100, color=AZUL, marker="o", ms=3)
    for m, c in (("2022-05", LARANJA), ("2023-05", LARANJA)):
        v = rz[pd.Period(m)] * 100
        ax[0].annotate(f"{v:.0f}%", (m, v), textcoords="offset points", xytext=(0, 8), ha="center", color=c, fontweight="bold")
    ax[0].set_xticks(range(0, len(rz), 3)); ax[0].set_xticklabels(mes_label(rz.index)[::3], rotation=45, ha="right")
    ax[0].set_ylim(-3, 105); ax[0].set_ylabel("Produção ÷ consumo do mês (%)"); ax[0].set_title("A produção solar passou de 42% a 91% do consumo")
    ax[1].axhline(0, color="black", lw=0.8)
    ax[1].plot(p22.index, p22.values, color=CINZA, label="maio/2022"); ax[1].plot(p23.index, p23.values, color=AZUL, label="maio/2023")
    ax[1].fill_between(p23.index, p23.values, 0, where=p23.values < 0, interpolate=True, color=AZUL, alpha=0.15)
    ax[1].set_xlabel("Hora do dia (hora local)"); ax[1].set_ylabel("Posição líquida média (MWh por hora)")
    ax[1].set_title("Acima de zero compra; abaixo de zero vende"); ax[1].legend(frameon=False); ax[1].set_xticks(range(0, 24, 3))
    salva(fig, "a_producao_e_risco.png", saida)

    # (d) empresas contra residências: consumo por ponto de medição
    pp = calc.consumo_por_ponto_mensal(tr, cl)
    res, emp = pp[0], pp[1]
    P = pd.Period
    N["res_kwh_ponto_dia_jan22"] = round(float(res[P("2022-01")]), 2); N["res_kwh_ponto_dia_jul22"] = round(float(res[P("2022-07")]), 2)
    N["res_kwh_ponto_dia_dez22"] = round(float(res[P("2022-12")]), 2)
    N["res_razao_inverno_verao_jan22_jul22"] = round(float(res[P("2022-01")] / res[P("2022-07")]), 2)
    N["res_razao_inverno_verao_dez22_jul22"] = round(float(res[P("2022-12")] / res[P("2022-07")]), 2)
    N["emp_kwh_ponto_dia_jul22"] = round(float(emp[P("2022-07")]), 1); N["emp_kwh_ponto_dia_jan22"] = round(float(emp[P("2022-01")]), 1); N["emp_kwh_ponto_dia_jan23"] = round(float(emp[P("2023-01")]), 1)
    N["emp_variacao_jan22_jan23_pct"] = round(calc.variacao_percentual(emp[P("2022-01")], emp[P("2023-01")]), 1)
    N["res_variacao_jan22_jan23_pct"] = round(calc.variacao_percentual(res[P("2022-01")], res[P("2023-01")]), 1)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for a, s, c, t in ((ax[0], res, AZUL, "Residências"), (ax[1], emp, LARANJA, "Empresas")):
        a.plot(mes_label(s.index), s.values, color=c, marker="o", ms=3)
        a.set_xticks(range(0, len(s), 3)); a.set_xticklabels(mes_label(s.index)[::3], rotation=45, ha="right")
        a.set_ylabel("Consumo médio (kWh por ponto e dia)"); a.set_title(t); a.set_ylim(0, s.max() * 1.15)
    ax[0].annotate(f"inverno ≈ {N['res_razao_inverno_verao_jan22_jul22']:.1f}× o verão".replace(".", ","), (0.35, 0.85), xycoords="axes fraction", color=AZUL, fontweight="bold")
    ax[1].annotate(f"jan/22 → jan/23: {N['emp_variacao_jan22_jan23_pct']:+.0f}%".replace("-", "−"), (0.05, 0.1), xycoords="axes fraction", color=LARANJA, fontweight="bold")
    fig.suptitle("Consumo por ponto de medição: residências oscilam com a estação; empresas caíram de um inverno ao outro", y=1.02)
    salva(fig, "d_empresas_e_residencias.png", saida)

    # (e) capacidade instalada
    cap = calc.capacidade_mw_por_data(cl)
    N["capacidade_mw_inicio"] = round(float(cap.total.iloc[0]), 1); N["capacidade_mw_fim"] = round(float(cap.total.iloc[-1]), 1)
    N["capacidade_residencial_mw_inicio"] = round(float(cap.residencial.iloc[0]), 1); N["capacidade_residencial_mw_fim"] = round(float(cap.residencial.iloc[-1]), 1)
    N["capacidade_empresas_mw_inicio"] = round(float(cap.empresas.iloc[0]), 1); N["capacidade_empresas_mw_fim"] = round(float(cap.empresas.iloc[-1]), 1)
    N["capacidade_data_inicio"] = str(cap.index[0].date()); N["capacidade_data_fim"] = str(cap.index[-1].date())
    N["pontos_medicao_inicio"] = int(cl[cl.date == cl.date.min()].eic_count.sum()); N["pontos_medicao_fim"] = int(cl[cl.date == cl.date.max()].eic_count.sum())
    fig, ax = plt.subplots(figsize=(7.5, 4))
    ax.stackplot(cap.index, cap.residencial, cap.empresas, colors=[AZUL, LARANJA], labels=["Residências", "Empresas"], alpha=0.85)
    ax.set_ylim(0, 170)
    ax.xaxis.set_major_locator(matplotlib.dates.MonthLocator(interval=3)); ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%m/%y"))
    ax.annotate(f"{N['capacidade_mw_inicio']:.1f} MW".replace(".", ","), (cap.index[0], cap.total.iloc[0]), textcoords="offset points", xytext=(5, 8), fontweight="bold")
    ax.annotate(f"{N['capacidade_mw_fim']:.1f} MW".replace(".", ","), (cap.index[-1], cap.total.iloc[-1]), textcoords="offset points", xytext=(-55, 8), fontweight="bold")
    ax.set_ylabel("Capacidade solar instalada (MW)"); ax.set_title("A capacidade instalada da carteira mais que dobrou"); ax.legend(loc="upper left", frameon=False)
    salva(fig, "e_capacidade_instalada.png", saida)

    # (f) preço
    dia = pr.set_index("datetime").euros_per_mwh
    N["preco_max_eur_mwh"] = float(dia.max()); N["preco_mediana_eur_mwh"] = round(float(dia.median()), 1)
    N["horas_preco_zero_ou_negativo"] = int((dia <= 0).sum())
    mx = dia.groupby(dia.index.normalize()).max(); me = dia.groupby(dia.index.normalize()).mean()
    fig, ax = plt.subplots(1, 2, figsize=(11, 4), gridspec_kw={"width_ratios": [1.7, 1]})
    ax[0].plot(me.index, me.values, color=AZUL, lw=1, label="Preço médio do dia")
    ax[0].scatter([mx.idxmax()], [mx.max()], color=LARANJA, zorder=3)
    ax[0].annotate("17/08/2022: 4.000 €/MWh em uma hora\n(evento real, confirmado em H15)", (mx.idxmax(), mx.max()), textcoords="offset points", xytext=(-175, -50), color=LARANJA, arrowprops=dict(arrowstyle="-", color=LARANJA))
    ax[0].set_ylabel("€/MWh"); ax[0].set_title("O preço da energia na crise de 2022"); ax[0].legend(frameon=False, loc="center left")
    nomes = ["Série\ninteira", "Crise\nago–nov/22", "Calmo\nfev–mai/23"]
    razoes = [valor("h08_razao_serie"), valor("h08_razao_crise"), valor("h08_razao_janelas")]   # H08
    barras = ax[1].bar(nomes, razoes, color=[AZUL, AZUL, CINZA])
    for b, v in zip(barras, razoes):
        ax[1].text(b.get_x() + b.get_width() / 2, v + 0.05, f"{v:.2f}×".replace(".", ","), ha="center", fontweight="bold")
    ax[1].set_ylabel("Preço das 10% horas mais caras ÷ mediana"); ax[1].set_title("Quão mais cara é a hora cara")
    salva(fig, "f_preco.png", saida)

    # (b) tempo e (c) autoconsumo: figuras com números dos resultados das hipóteses
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    faixas = ["acima de 10 °C", "0 a 10 °C", "−10 a 0 °C", "abaixo de −10 °C"]
    incl = [-valor("h24_faixa_maior_10"), -valor("h24_faixa_10_a_0"), -valor("h24_faixa_0_a_menos10"), -valor("h24_faixa_menor_10")]   # H24, modelo em faixas: consumo a mais (% do consumo médio) por °C a menos
    barras = ax[0].bar(faixas, incl, color=[CINZA, AZUL, AZUL, AZUL])
    for b, v in zip(barras, incl):
        ax[0].text(b.get_x() + b.get_width() / 2, v + 0.12, f"{v:.2f}%".replace(".", ","), ha="center", fontweight="bold")
    ax[0].set_ylabel("Consumo a mais por °C a menos (% do consumo médio)"); ax[0].set_title("Consumo das casas por °C a menos, por faixa (H24)")
    ax[0].tick_params(axis="x", labelsize=8)
    zeros = [valor("h04_zeros_sem_neve"), valor("h04_zeros_com_neve")]   # H04
    ax[1].bar(["Sem neve acumulada", "Com neve acumulada"], zeros, color=[CINZA, AZUL])
    for i, v in enumerate(zeros):
        ax[1].text(i, v + 0.2, f"{v}%".replace(".", ","), ha="center", fontweight="bold")
    ax[1].set_ylabel("Dias sem produção ao meio-dia (%)"); ax[1].set_title("Dias sem produção ao meio-dia, com e sem neve (H04)")
    salva(fig, "b_efeito_do_tempo.png", saida)

    fig, ax = plt.subplots(figsize=(6.5, 4))
    grupos = ["Residências", "Empresas", "Todas"]; efeito = [valor("h16_efeito_residencial"), valor("h16_efeito_empresas"), valor("h16_efeito_todas")]   # H16
    barras = ax.bar(grupos, efeito, color=[AZUL, LARANJA, CINZA])
    for b, v in zip(barras, efeito):
        ax.text(b.get_x() + b.get_width() / 2, v - 3.2, f"{v:.1f}%".replace(".", ","), ha="center", fontweight="bold", color="white")
    ax.axhline(0, color="black", lw=0.8); ax.set_ylabel("Consumo por ponto: dia claro contra nublado (%)")
    ax.set_title("O consumo medido cai nas horas de sol (10h–15h)")
    salva(fig, "c_consumo_liquido.png", saida)

    (saida / "numeros_calculados.json").write_text(json.dumps(N, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for k, v in sorted(N.items()):
        print(f"{k}: {v}")

if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]) if len(sys.argv) > 2 else AQUI)
