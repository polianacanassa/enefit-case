"""H14 — A unidade do alvo é kWh. Teste de física (tempo medido, sem preço).
Uso: python3 -I H14-unidade-do-alvo.py <dir_dados>
"""
import sys, pandas as pd, numpy as np
d = sys.argv[1]
tr = pd.read_csv(f"{d}/train.csv", parse_dates=["datetime"])
cl = pd.read_csv(f"{d}/client.csv", parse_dates=["date"])
hw = pd.read_csv(f"{d}/historical_weather.csv", parse_dates=["datetime"])

tr["dia"] = tr.datetime.dt.normalize()
# Dias de céu claro (jun–jul): média de cloudcover_total (histórico, todas as estações) 8h–16h < 15%
hw["dia"] = hw.datetime.dt.normalize()
m = hw[(hw.datetime.dt.hour.between(8, 16)) & (hw.datetime.dt.month.isin([6, 7]))]
nuv = m.groupby("dia").cloudcover_total.mean()
claros = nuv[nuv < 15].index
print("dias claros jun–jul:", len(claros), sorted(d.strftime("%Y-%m-%d") for d in claros))

# capacidade: foto de D-2
cl["dia"] = cl.date + pd.Timedelta(days=2)
chave = ["county", "is_business", "product_type"]
prod = tr[(tr.is_consumption == 0) & tr.dia.isin(claros)].merge(
    cl[chave + ["dia", "installed_capacity"]], on=chave + ["dia"], how="inner")
prod = prod[prod.installed_capacity > 0]
prod["kwh_kw"] = prod.target / prod.installed_capacity
print("linhas de produção em dias claros com capacidade:", len(prod))

# (1) máximo horário por kW por unidade
mx = prod.groupby("prediction_unit_id").kwh_kw.max()
print("\n(1) máx horário por kW, por unidade (n=%d)" % len(mx))
print(mx.describe(percentiles=[.05, .25, .5, .75, .95]).round(3).to_string())
print("máximo global: %.3f | fração de unidades em [0,6;1,0]: %.2f" % (mx.max(), mx.between(0.6, 1.0).mean()))

# (2) soma diária por kW, por unidade-dia
dia = prod.groupby(["prediction_unit_id", "dia"]).agg(s=("kwh_kw", "sum"), n=("kwh_kw", "size")).reset_index()
dia = dia[dia.n == 24]
print("\n(2) soma diária por kW (dias completos, n=%d)" % len(dia))
print(dia.s.describe(percentiles=[.05, .25, .5, .75, .95]).round(3).to_string())
med_un = dia.groupby("prediction_unit_id").s.median()
print("mediana por unidade: min %.2f, mediana %.2f, máx %.2f; fração em [3;7]: %.2f" % (
    med_un.min(), med_un.median(), med_un.max(), med_un.between(3, 7).mean()))

# (3) consumo anual por ponto de medição, residenciais, 2021-09-01..2022-08-31
ini, fim = pd.Timestamp("2021-09-01"), pd.Timestamp("2022-08-31")
c = tr[(tr.is_consumption == 1) & (tr.is_business == 0) & tr.dia.between(ini, fim)]
n_dias = c.groupby("prediction_unit_id").dia.nunique()
anual = c.groupby("prediction_unit_id").target.sum()
eic = cl[(cl.is_business == 0) & cl.date.between(ini, fim)].merge(
    tr[["prediction_unit_id"] + chave].drop_duplicates(), on=chave).groupby("prediction_unit_id").eic_count.mean()
r = pd.DataFrame({"anual": anual, "dias": n_dias, "eic": eic}).dropna()
print("\n(3) dias por unidade: min", r.dias.min(), "máx", r.dias.max())
r["por_ponto"] = r.anual / r.eic
print("consumo anual por ponto (kWh/ano), unidades residenciais n=%d" % len(r))
print(r.por_ponto.describe(percentiles=[.05, .25, .5, .75, .95]).round(0).to_string())
print("fração em [1500;20000]: %.2f" % r.por_ponto.between(1500, 20000).mean())
print("total agregado / total pontos: %.0f" % (r.anual.sum() / r.eic.sum()))
