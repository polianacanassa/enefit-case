"""H20 — Posição líquida da carteira (consumo − produção, kWh) por hora, maio–agosto de 2022 e de 2023.
Uso: python3 -I H20-posicao-liquida-sazonal.py <dir_dados>
Teste descritivo (tempo medido); sem previsão nem erro. Hora do alvo em hora local da Estônia (como `train.csv`).
Pré-registro: venda = posição líquida < 0 na hora; "dia com venda às 11h–14h" = ao menos uma dessas horas (11, 12, 13, 14) com posição < 0;
"compra às 20h–5h" = todas as horas 20–23 e 0–5 do dia civil com posição > 0 (versão estrita) e, como leitura alternativa, ao menos uma hora em compra;
razão das frações de horas de venda (11h–14h) de maio/23 e maio/22. Dias com hora ausente (troca de horário) entram com as horas disponíveis.
"""
import sys, pandas as pd, numpy as np
d = sys.argv[1]
tr = pd.read_csv(f"{d}/train.csv", parse_dates=["datetime"], usecols=["datetime", "is_consumption", "prediction_unit_id", "target"])
print("linhas com alvo nulo (descartadas, decisão H02):", int(tr.target.isna().sum()))
tr = tr[tr.target.notna()]
g = tr.groupby(["datetime", "is_consumption"]).target.sum().unstack()
g.columns = ["producao", "consumo"]
g["liq"] = g.consumo - g.producao
# horas em que uma das séries está incompleta (nº de unidades diferente do esperado)
n = tr.groupby(["datetime", "is_consumption"]).prediction_unit_id.nunique().unstack()
print("nº de unidades por hora: min/máx consumo", int(n[1].min()), int(n[1].max()), "| produção", int(n[0].min()), int(n[0].max()))
# o nº de unidades cresce no tempo (61 em set/2021 a 69 em nov/2022), quase constante dentro de cada mês: a posição usa todas as unidades presentes em cada hora
# (uma primeira versão filtrava as horas "completas" pela moda do nº de unidades e eliminava meses inteiros; foi removida antes do veredito, ver "Desvios")
n_tot = n.sum(axis=1)
print("unidades por hora (soma consumo+produção): min", int(n_tot.min()), "máx", int(n_tot.max()), "| horas:", len(g))
g["dia"] = g.index.normalize(); g["h"] = g.index.hour
def periodo(ano, m0=5, m1=8):
    return g[(g.index.year == ano) & (g.index.month >= m0) & (g.index.month <= m1)]
pd.set_option("display.width", 220)
def resumo(ano, m0=5, m1=8, rotulo=None):
    x = periodo(ano, m0, m1)
    dias = x.groupby("dia")
    completo = dias.h.nunique() >= 22   # dia quase completo
    mid = x[(x.h >= 11) & (x.h <= 14)]
    venda_dia = mid.groupby("dia").liq.min() < 0
    noite = x[(x.h >= 20) | (x.h <= 5)]
    comprou_todas = noite.groupby("dia").liq.min() > 0
    comprou_alguma = noite.groupby("dia").liq.max() > 0
    fr_h_venda_mid = float((mid.liq < 0).mean())
    return dict(periodo=rotulo or f"{ano} mai–ago", dias=int(x.dia.nunique()), dias_com_venda_11_14=float(venda_dia.mean()),
                dias_compra_estrita_20_5=float(comprou_todas.mean()), dias_alguma_compra_20_5=float(comprou_alguma.mean()),
                frac_horas_venda_11_14=fr_h_venda_mid)
rows = [resumo(2022), resumo(2023)]
print("\n== Fração de dias e de horas (maio a agosto)")
print(pd.DataFrame(rows).round(4).to_string(index=False))
m22, m23 = resumo(2022, 5, 5, "maio/22"), resumo(2023, 5, 5, "maio/23")
print(pd.DataFrame([m22, m23]).round(4).to_string(index=False))
r = m23["frac_horas_venda_11_14"] / m22["frac_horas_venda_11_14"] if m22["frac_horas_venda_11_14"] > 0 else float("inf")
print(f"\nrazão frações de horas de venda (11h–14h) maio/23 ÷ maio/22: {r:.2f}  (critério: ≥2)")
print("\n== Por mês (fração de dias com venda em ao menos uma hora das 11h–14h)")
for ano in (2022, 2023):
    for m in range(5, 9):
        print(ano, m, {k: round(v, 3) if isinstance(v, float) else v for k, v in resumo(ano, m, m).items() if k != "periodo"})
# níveis: posição líquida mínima ao meio-dia e razão produção/consumo
x = periodo(2023); mid = x[(x.h >= 11) & (x.h <= 14)]
print("\n2023 mai–ago, 11h–14h: produção/consumo médios (kWh):", round(mid.producao.mean()), round(mid.consumo.mean()), "| razão", round(mid.producao.sum() / mid.consumo.sum(), 3))
x2 = periodo(2022); mid2 = x2[(x2.h >= 11) & (x2.h <= 14)]
print("2022 mai–ago, 11h–14h: produção/consumo médios (kWh):", round(mid2.producao.mean()), round(mid2.consumo.mean()), "| razão", round(mid2.producao.sum() / mid2.consumo.sum(), 3))
print("posição líquida 2023 mai–ago, 11h–14h: p5/mediana/p95 (kWh):", [round(v) for v in mid.liq.quantile([.05, .5, .95])])
print("faixa de datas disponível:", g.index.min(), g.index.max())

# Sensibilidade (acrescentada DEPOIS da primeira leitura; fora do critério): fração de horas de venda em todas as 24 h e horas de venda por dia
print("\n== Sensibilidade (fora do critério): venda em qualquer hora do dia")
for rot, a, b in (("maio/22", "2022-05-01", "2022-06-01"), ("maio/23", "2023-05-01", "2023-06-01")):
    x = g[(g.index >= a) & (g.index < b)]
    print(rot, "| fração de horas com venda (24 h):", round(float((x.liq < 0).mean()), 4), "| horas de venda por dia (média):", round(float((x.liq < 0).groupby(x.dia).sum().mean()), 2))
x22 = g[(g.index >= "2022-05-01") & (g.index < "2022-06-01")]; x23 = g[(g.index >= "2023-05-01") & (g.index < "2023-06-01")]
print("razão das frações de horas de venda (24 h) maio/23 ÷ maio/22:", round(float((x23.liq < 0).mean() / (x22.liq < 0).mean()), 2))
print("unidades por hora: maio/22 média", round(float(n_tot[(n_tot.index >= "2022-05-01") & (n_tot.index < "2022-06-01")].mean()), 1), "| maio/23 média", round(float(n_tot[(n_tot.index >= "2023-05-01") & (n_tot.index < "2023-06-01")].mean()), 1))
print("capacidade: produção média 11h–14h (kWh) maio/22 e maio/23:", round(float(x22[(x22.h >= 11) & (x22.h <= 14)].producao.mean())), round(float(x23[(x23.h >= 11) & (x23.h <= 14)].producao.mean())))
