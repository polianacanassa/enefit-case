"""H05 — Produção noturna não fotovoltaica. Teste de física/comportamento (tempo medido).
Uso: python3 -I H05-producao-noturna.py <dir_dados>
"""
import sys, pandas as pd, numpy as np
d = sys.argv[1]
tr = pd.read_csv(f"{d}/train.csv", parse_dates=["datetime"])
p = tr[tr.is_consumption == 0].copy()
p["mes"], p["h"] = p.datetime.dt.month, p.datetime.dt.hour
print("unidades de produção:", p.prediction_unit_id.nunique(), "| linhas nulas:", p.target.isna().sum())
print("referência: % de produção >0 nas horas 23,0,1,2:", round(100 * (p[p.h.isin([23, 0, 1, 2])].target > 0).mean(), 1), "(todos os meses)")

# meio-dia de junho (hora 12) por unidade: junho de 2022 (único junho completo)
ref = p[(p.mes == 6) & (p.h == 12)].groupby("prediction_unit_id").target.mean().rename("meio_dia_jun")
info = p.groupby("prediction_unit_id")[["county", "is_business", "product_type"]].first()

def noite(h0_list, meses, nome):
    x = p[p.mes.isin(meses) & p.h.isin(h0_list)]
    return x.groupby("prediction_unit_id").target.mean().rename(nome)

# janela principal: 22h–3h em dez–jan; controle: a janela deslocada ±2 h (20h–1h e 0h–5h)
JAN = {"22h–3h (principal)": [22, 23, 0, 1, 2, 3], "−2 h (20h–1h)": [20, 21, 22, 23, 0, 1], "+2 h (0h–5h)": [0, 1, 2, 3, 4, 5]}
res = pd.concat([info, ref], axis=1)
for nome, hs in JAN.items():
    res[nome + " dez–jan"] = noite(hs, [12, 1], nome)
    res[nome + " razão"] = res[nome + " dez–jan"] / res.meio_dia_jun
res["noite_jun (22h–3h)"] = noite(JAN["22h–3h (principal)"], [6], "x")
res["razão jun"] = res["noite_jun (22h–3h)"] / res.meio_dia_jun
print("\nUnidades:", len(res), "| meio-dia de junho ≤0 em:", int((res.meio_dia_jun <= 0).sum()))
res = res[res.meio_dia_jun > 0]
for nome in JAN:
    r = res[nome + " razão"]
    print(f"\n[{nome}] razão = produção média noturna dez–jan ÷ produção média do meio-dia de junho")
    print(f"  unidades >1%: {int((r > 0.01).sum())} de {len(r)} | >0,1%: {int((r > 0.001).sum())} | zero exato: {int((res[nome + ' dez–jan'] == 0).sum())}")
    print("  quantis:", r.quantile([0, .25, .5, .75, .9, 1]).round(4).to_dict())
r = res["22h–3h (principal) razão"]
top = res.assign(razao=r).sort_values("razao", ascending=False)[["county", "is_business", "product_type", "meio_dia_jun", "22h–3h (principal) dez–jan", "razao", "−2 h (20h–1h) razão", "+2 h (0h–5h) razão", "razão jun"]]
print("\nTop 12 unidades por razão noturna (dez–jan, janela principal):")
print(top.head(12).round(4).to_string())
print("\nPor is_business e product_type (mediana da razão principal; n; n>1%):")
g = res.assign(razao=r).groupby(["is_business", "product_type"]).razao.agg(["size", "median", lambda s: int((s > 0.01).sum())])
g.columns = ["n", "mediana", "n>1%"]
print(g.round(4).to_string())
print("\nRazão em junho (22h–3h ÷ meio-dia de junho): mediana", round(res["razão jun"].median(), 4), "| unidades >1%:", int((res["razão jun"] > 0.01).sum()))
# perfil horário médio em dez–jan para a carteira inteira
perf = p[p.mes.isin([12, 1])].groupby("h").target.mean()
print("\nPerfil horário médio dez–jan (kWh por unidade):", perf.round(2).to_dict())
# fração de unidade-horas >0 em dez–jan à noite
x = p[p.mes.isin([12, 1]) & p.h.isin(JAN["22h–3h (principal)"])]
print("fração de observações >0 em dez–jan, 22h–3h:", round((x.target > 0).mean(), 3), "| mediana do valor quando >0:", round(x[x.target > 0].target.median(), 3))
# a mesma fração por hora do dia (para ver se o pico noturno é uma hora específica)
print("fração >0 por hora (dez–jan):", {int(h): round(float((g2.target > 0).mean()), 2) for h, g2 in p[p.mes.isin([12, 1])].groupby("h")})
