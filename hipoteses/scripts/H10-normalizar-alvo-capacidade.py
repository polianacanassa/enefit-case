"""H10 — Alvo normalizado (kW instalado / ponto de medição, foto D-2) vs alvo em nível. Validação temporal no relógio.
Uso: python3 -I H10-normalizar-alvo-capacidade.py <dir_dados>   (requer lightgbm, pandas, numpy)
Pré-registro do desenho (fixado antes de ver resultados):
  janelas = fev, mar, abr e mai de 2023 (as 4 últimas janelas mensais completas);
  para cada janela o modelo é treinado UMA vez com alvos até (início da janela − 2 dias) e prevê todos os dias da janela
  (sem retreino diário); LightGBM, objetivo L2, 300 árvores, lr 0.1, 63 folhas, sem ajuste;
  atributos IDÊNTICOS em A e B (inclusive lags em nível); A: alvo em nível; B: alvo ÷ denominador, previsão × denominador;
  denominador: installed_capacity (produção) ou eic_count (consumo), foto de client.csv de D-2;
  clima: previsão com hours_ahead 22–45 (rodada de D-1) por condado; condados sem estação usam a média das 112 estações.
Sensibilidade 1 (pré-registrada): B_w = B com peso de amostra = denominador (imita a perda em nível).
Sensibilidade 2 (ACRESCENTADA depois da primeira leitura, por ambiguidade de "mesmos atributos"): B_n e B_nw = B e B_w com os lags
  em escala normalizada (lag ÷ denominador), isto é, a mesma informação na mesma escala do alvo. O veredito principal segue a versão literal (B).
"""
import sys, time, numpy as np, pandas as pd, lightgbm as lgb
d = sys.argv[1]
t0 = time.time()
def log(m): print(f"[{time.time()-t0:6.0f}s] {m}", flush=True)

# ---------- clima previsto (D-1) por condado ----------
mp = pd.read_csv(f"{d}/weather_station_to_county_mapping.csv").dropna(subset=["county"])
mp["la"], mp["lo"] = mp.latitude.round(1), mp.longitude.round(1)
mp = mp[["la", "lo", "county"]].astype({"county": int})
cols = ["temperature", "dewpoint", "cloudcover_total", "cloudcover_low", "cloudcover_mid", "cloudcover_high",
        "10_metre_u_wind_component", "10_metre_v_wind_component", "direct_solar_radiation",
        "surface_solar_radiation_downwards", "snowfall", "total_precipitation"]
fw = pd.read_csv(f"{d}/forecast_weather.csv", parse_dates=["origin_datetime", "forecast_datetime"],
                 usecols=["latitude", "longitude", "origin_datetime", "hours_ahead", "forecast_datetime"] + cols)
fw = fw[fw.hours_ahead.between(22, 45)].sort_values("origin_datetime").groupby(["latitude", "longitude", "forecast_datetime"]).tail(1)
for c in ("direct_solar_radiation", "surface_solar_radiation_downwards"):
    fw[c] = fw[c].clip(lower=0)
fw["la"], fw["lo"] = fw.latitude.round(1), fw.longitude.round(1)
nac = fw.groupby("forecast_datetime")[cols].mean().reset_index().rename(columns={"forecast_datetime": "datetime"})
cw = fw.merge(mp, on=["la", "lo"]).groupby(["county", "forecast_datetime"])[cols].mean().reset_index().rename(columns={"forecast_datetime": "datetime"})
log(f"clima: {len(cw)} linhas condado-hora")

# ---------- alvo + foto D-2 ----------
tr = pd.read_csv(f"{d}/train.csv", parse_dates=["datetime"])
cl = pd.read_csv(f"{d}/client.csv", parse_dates=["date"])
tr["dia"] = tr.datetime.dt.normalize()
cl["dia"] = cl.date + pd.Timedelta(days=2)
k = ["county", "is_business", "product_type"]
df = tr.merge(cl[k + ["dia", "installed_capacity", "eic_count"]], on=k + ["dia"], how="inner")
df = df[df.target.notna()].copy()
df["den"] = np.where(df.is_consumption == 0, df.installed_capacity, df.eic_count)
df = df[df.den > 0]
# lags de 48 h e 168 h (disponíveis às 11h de D-1: alvo até D-2)
base = tr[["prediction_unit_id", "is_consumption", "datetime", "target"]]
for h in (48, 168):
    l = base.assign(datetime=base.datetime + pd.Timedelta(hours=h)).rename(columns={"target": f"lag{h}"})
    df = df.merge(l, on=["prediction_unit_id", "is_consumption", "datetime"], how="left")
df = df.merge(cw, on=["county", "datetime"], how="left")
miss = df.temperature.isna() & df.county.isin(set(range(16)) - set(mp.county))
fb = df.loc[miss, ["datetime"]].merge(nac, on="datetime", how="left")
for c in cols:
    df.loc[miss, c] = fb[c].values
df["hour"], df["dow"], df["month"], df["doy"] = df.datetime.dt.hour, df.datetime.dt.dayofweek, df.datetime.dt.month, df.datetime.dt.dayofyear
df["unit"] = df.prediction_unit_id.astype("category")
FEATS = ["hour", "dow", "month", "doy", "county", "is_business", "product_type", "is_consumption", "unit", "installed_capacity", "eic_count",
         "lag48", "lag168"] + cols
log(f"tabela: {len(df)} linhas; sem clima: {int(df.temperature.isna().sum())}")
df["lag48n"], df["lag168n"] = df.lag48 / df.den, df.lag168 / df.den
FEATS_N = [f for f in FEATS if f not in ("lag48", "lag168")] + ["lag48n", "lag168n"]
first = df.groupby("prediction_unit_id").datetime.min()

PARAMS = dict(objective="regression", n_estimators=300, learning_rate=0.1, num_leaves=63, n_jobs=4, verbose=-1, random_state=0)
JANELAS = [("2023-02-01", "2023-03-01"), ("2023-03-01", "2023-04-01"), ("2023-04-01", "2023-05-01"), ("2023-05-01", "2023-06-01")]
rows = []
for a, b in JANELAS:
    ini, fim = pd.Timestamp(a), pd.Timestamp(b)
    trn = df[df.datetime < ini - pd.Timedelta(days=1)]   # alvos até (início − 2 dias) 23h
    tst = df[(df.datetime >= ini) & (df.datetime < fim)]
    log(f"janela {a}: treino {len(trn)} | teste {len(tst)}")
    ya = lgb.LGBMRegressor(**PARAMS).fit(trn[FEATS], trn.target)
    pa = ya.predict(tst[FEATS])
    mb = lgb.LGBMRegressor(**PARAMS).fit(trn[FEATS], trn.target / trn.den)
    pb = mb.predict(tst[FEATS]) * tst.den.values
    mw = lgb.LGBMRegressor(**PARAMS).fit(trn[FEATS], trn.target / trn.den, sample_weight=trn.den)
    pw = mw.predict(tst[FEATS]) * tst.den.values
    mn = lgb.LGBMRegressor(**PARAMS).fit(trn[FEATS_N], trn.target / trn.den)
    pn = mn.predict(tst[FEATS_N]) * tst.den.values
    mnw = lgb.LGBMRegressor(**PARAMS).fit(trn[FEATS_N], trn.target / trn.den, sample_weight=trn.den)
    pnw = mnw.predict(tst[FEATS_N]) * tst.den.values
    antigo = tst.prediction_unit_id.map(lambda u: (ini - first[u]).days > 365).values
    for nome, p in (("A", pa), ("B", pb), ("B_w", pw), ("B_n", pn), ("B_nw", pnw)):
        e = np.abs(tst.target.values - p)
        rows.append(dict(janela=a[:7], versao=nome, n=len(tst), mae=e.mean(), mae_antigas=e[antigo].mean(), mae_novas=e[~antigo].mean() if (~antigo).any() else np.nan,
                         mae_prod=e[tst.is_consumption.values == 0].mean(), mae_cons=e[tst.is_consumption.values == 1].mean(),
                         n_novas=int((~antigo).sum())))
        # por tipo de dia: dias 1–2 do mês vs resto
        dm = tst.datetime.dt.day.values
        rows[-1]["mae_dia1_2"] = e[dm <= 2].mean(); rows[-1]["mae_resto"] = e[dm > 2].mean()
r = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print("\n== MAE (kWh por unidade-hora) por janela e versão")
print(r.round(3).to_string(index=False))
pv = r.pivot(index="janela", columns="versao", values="mae")
print("\n== Redução relativa do MAE total de B e B_w em relação a A (positivo = B melhor)")
red = pd.DataFrame({v: 1 - pv[v] / pv.A for v in ("B", "B_w", "B_n", "B_nw")})
print((red * 100).round(2).to_string())
print("média:", (red.mean() * 100).round(2).to_dict(), "| janelas com redução ≥3%:", (red >= 0.03).sum().to_dict())
for g in ("mae_antigas", "mae_novas", "mae_prod", "mae_cons", "mae_dia1_2", "mae_resto"):
    pg = r.pivot(index="janela", columns="versao", values=g)
    print(f"\n{g}: redução vs A (%)")
    print((100 * (1 - pg[["B", "B_w", "B_n", "B_nw"]].div(pg.A, axis=0))).round(1).to_string())
