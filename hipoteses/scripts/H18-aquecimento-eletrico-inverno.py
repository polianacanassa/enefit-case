"""H18 — Consumo residencial de inverno puxado por aquecimento elétrico. Passo EXPLICATIVO (temperatura medida de D).
Uso: python3 -I H18-aquecimento-eletrico-inverno.py <dir_dados>
Tempo medido (não é teste de modelo). Consumo diário por ponto de medição (eic_count, foto de D-2) ÷ média do consumo da unidade em nov–mar,
de modo que a inclinação já sai como fração do consumo médio de inverno por °C.
"""
import sys, pandas as pd, numpy as np
d = sys.argv[1]
FERIADOS = pd.to_datetime(["2021-12-24", "2021-12-25", "2021-12-26", "2022-01-01", "2022-02-24", "2022-12-24", "2022-12-25", "2022-12-26",
                           "2023-01-01", "2023-02-24", "2022-06-23", "2022-06-24"])
mp = pd.read_csv(f"{d}/weather_station_to_county_mapping.csv").dropna(subset=["county"])
mp["la"], mp["lo"] = mp.latitude.round(1), mp.longitude.round(1)
mp = mp[["la", "lo", "county"]].astype({"county": int})
hw = pd.read_csv(f"{d}/historical_weather.csv", parse_dates=["datetime"], usecols=["datetime", "latitude", "longitude", "temperature"])
hw["la"], hw["lo"] = hw.latitude.round(1), hw.longitude.round(1)
hw = hw.merge(mp, on=["la", "lo"])
hw["dia"] = hw.datetime.dt.normalize()
tmp = hw.groupby(["county", "dia"]).agg(temp=("temperature", "mean"), nh=("datetime", "nunique")).reset_index()
tmp = tmp[tmp.nh == 24].drop(columns="nh")

tr = pd.read_csv(f"{d}/train.csv", parse_dates=["datetime"])
cl = pd.read_csv(f"{d}/client.csv", parse_dates=["date"])
c = tr[(tr.is_consumption == 1) & (tr.is_business == 0)].copy()
c["dia"] = c.datetime.dt.normalize()
cl["dia"] = cl.date + pd.Timedelta(days=2)
k = ["county", "is_business", "product_type"]
c = c.merge(cl[k + ["dia", "eic_count"]], on=k + ["dia"])
c = c[c.eic_count > 0]
dd = c.groupby(["prediction_unit_id", "county", "dia"]).agg(cons=("target", "sum"), n=("target", "count"), eic=("eic_count", "first")).reset_index()
dd = dd[dd.n == 24]
dd["pp"] = dd.cons / dd.eic
dd = dd.merge(tmp, on=["county", "dia"])
dd["mes"] = dd.dia.dt.month
dd["tipo"] = np.where(dd.dia.isin(FERIADOS), "feriado", np.where(dd.dia.dt.dayofweek >= 5, "fim de semana", "útil"))
inv = dd[dd.mes.isin([11, 12, 1, 2, 3])].copy()
ver = dd[dd.mes.isin([6, 7, 8])].copy()
print("residenciais: unidades", dd.prediction_unit_id.nunique(), "| condados", dd.county.nunique())
print("inverno: unidade-dias", len(inv), "| dias", inv.dia.nunique(), "| temperatura diária média %.1f °C (min %.1f, máx %.1f)" % (inv.temp.mean(), inv.temp.min(), inv.temp.max()))
print("verão: unidade-dias", len(ver), "| temperatura média %.1f °C" % ver.temp.mean())
# denominador: média do consumo por ponto da unidade em nov–mar (nos dois casos, para comparar na mesma escala)
den = inv.groupby("prediction_unit_id").pp.mean().rename("den")
print("consumo médio de inverno por ponto (kWh/dia): média das unidades %.2f; verão %.2f; razão inverno/verão %.2f" % (
    den.mean(), ver.pp.mean(), den.mean() / ver.pp.mean()))
inv = inv.join(den, on="prediction_unit_id"); ver = ver.join(den, on="prediction_unit_id")
for x in (inv, ver):
    x["y"] = x.pp / x.den

def ols(x, y):
    xm, ym = x.mean(), y.mean()
    b = ((x - xm) * (y - ym)).sum() / ((x - xm) ** 2).sum()
    a = ym - b * xm
    r2 = 1 - ((y - a - b * x) ** 2).sum() / ((y - ym) ** 2).sum()
    return b, a, r2

print("\n== Regressões poolada (consumo por ponto ÷ média de inverno da unidade ~ temperatura média diária do condado)")
res = {}
for estacao, x in (("inverno nov–mar", inv), ("verão jun–ago", ver)):
    for tipo in ["útil", "fim de semana", "feriado", "todos"]:
        s = x if tipo == "todos" else x[x.tipo == tipo]
        if len(s) < 50: continue
        b, a, r2 = ols(s.temp.values, s.y.values)
        res[(estacao, tipo)] = (b, a, r2, len(s))
        print(f"  {estacao:16s} {tipo:14s} n={len(s):6d}  inclinação={b*100:+.2f}% do consumo médio de inverno por °C | intercepto={a:.2f} | R²={r2:.3f}")
bi = res[("inverno nov–mar", "útil")][0]; bv = res[("verão jun–ago", "útil")][0]
print(f"\nrazão |inclinação verão| / |inclinação inverno| (dias úteis): {abs(bv)/abs(bi):.2f}  (critério: <0,33)")
print("em kWh/ponto/°C (dias úteis): inverno %.3f, verão %.3f" % (
    ols(inv[inv.tipo == "útil"].temp.values, inv[inv.tipo == "útil"].pp.values)[0], ols(ver[ver.tipo == "útil"].temp.values, ver[ver.tipo == "útil"].pp.values)[0]))

print("\n== Robustez: regressão por unidade (dias úteis; mediana entre unidades)")
rows = []
for u, g in inv[inv.tipo == "útil"].groupby("prediction_unit_id"):
    if len(g) > 40:
        b, a, r2 = ols(g.temp.values, g.y.values); rows.append((u, b, r2, len(g)))
r = pd.DataFrame(rows, columns=["u", "b", "r2", "n"])
print(f"  inverno: {len(r)} unidades | R² mediana={r.r2.median():.3f} (p25 {r.r2.quantile(.25):.3f}, p75 {r.r2.quantile(.75):.3f}) | inclinação mediana={r.b.median()*100:+.2f}%/°C | unidades com inclinação<0: {(r.b<0).mean()*100:.0f}%")
rows = []
for u, g in ver[ver.tipo == "útil"].groupby("prediction_unit_id"):
    if len(g) > 40:
        b, a, r2 = ols(g.temp.values, g.y.values); rows.append((u, b, r2))
rv = pd.DataFrame(rows, columns=["u", "b", "r2"])
print(f"  verão: {len(rv)} unidades | R² mediana={rv.r2.median():.3f} | inclinação mediana={rv.b.median()*100:+.2f}%/°C")

print("\n== Robustez: regressão poolada dentro de cada inverno e média nacional diária")
for nome, (a, b) in {"2021–22": ("2021-11-01", "2022-03-31"), "2022–23": ("2022-11-01", "2023-03-31")}.items():
    s = inv[(inv.dia >= a) & (inv.dia <= b) & (inv.tipo == "útil")]
    bb, aa, r2 = ols(s.temp.values, s.y.values)
    print(f"  {nome}: n={len(s)} inclinação={bb*100:+.2f}%/°C R²={r2:.3f}")
nac = inv[inv.tipo == "útil"].groupby("dia").agg(y=("y", "mean"), temp=("temp", "mean"))
bb, aa, r2 = ols(nac.temp.values, nac.y.values)
print(f"  série diária da carteira (média das unidades e condados; n={len(nac)} dias úteis): inclinação={bb*100:+.2f}%/°C R²={r2:.3f}")
print("\nconsumo médio por faixa de temperatura (inverno, dias úteis, y = fração da média de inverno):")
s = inv[inv.tipo == "útil"].assign(faixa=lambda z: pd.cut(z.temp, [-40, -15, -10, -5, 0, 5, 20]))
print(s.groupby("faixa", observed=True).y.agg(["size", "mean"]).round(3).to_string())
