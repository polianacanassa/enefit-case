"""H13 — Radiação negativa é ruído de arredondamento. Teste de dados.
Uso: python3 -I H13-radiacao-negativa.py <dir_dados>
"""
import sys, pandas as pd, numpy as np
d = sys.argv[1]
pd.set_option("display.width", 200)
fw = pd.read_csv(f"{d}/forecast_weather.csv", parse_dates=["origin_datetime", "forecast_datetime"])
hw = pd.read_csv(f"{d}/historical_weather.csv", parse_dates=["datetime"])

def analisa(df, cols, serie, ordem, nome):
    df = df.sort_values(serie + [ordem]).reset_index(drop=True)
    g = df.groupby(serie, sort=False)
    out = []
    for c in cols:
        ant, pro = g[c].shift(1), g[c].shift(-1)
        # vizinhança só vale se as horas forem consecutivas
        t = df[ordem]
        okA = (t - g[ordem].shift(1)) == (pd.Timedelta(hours=1) if ordem != "hours_ahead" else 1)
        okP = (g[ordem].shift(-1) - t) == (pd.Timedelta(hours=1) if ordem != "hours_ahead" else 1)
        viz = pd.concat([ant.where(okA), pro.where(okP)], axis=1).max(axis=1)
        neg = df[c] < 0
        print(f"\n[{nome}] {c}: n={len(df)}  nulos={df[c].isna().sum()}  negativos={neg.sum()}  mín={df[c].min():.4f}  máx={df[c].max():.1f}")
        if neg.sum() == 0:
            continue
        mag = -df.loc[neg, c]
        print("  magnitude: p50=%.4f p99=%.4f máx=%.4f | >1 Wh/m²: %d (%.4f%%)" % (
            mag.median(), mag.quantile(.99), mag.max(), (mag > 1).sum(), 100 * (mag > 1).mean()))
        v = viz[neg]
        print("  vizinhança ±1h (máx dos vizinhos): sem vizinho=%d; ≤5: %d; >5: %d; >50: %d; máx=%.2f" % (
            v.isna().sum(), (v <= 5).sum(), (v > 5).sum(), (v > 50).sum(), v.max()))
        hora = (df.loc[neg, "forecast_datetime"] if "forecast_datetime" in df else df.loc[neg, "datetime"]).dt.hour
        print("  por hora do dia:", hora.value_counts().sort_index().to_dict())
        out.append((c, (mag > 1).mean(), int((v > 5).sum()), int((v > 50).sum())))
    return df

analisa(fw, ["surface_solar_radiation_downwards", "direct_solar_radiation"],
        ["latitude", "longitude", "origin_datetime"], "hours_ahead", "previsão")
analisa(hw, ["shortwave_radiation", "direct_solar_radiation", "diffuse_radiation"],
        ["latitude", "longitude"], "datetime", "histórico")

# correlação radiação × produção por kW, antes e depois de truncar em zero
tr = pd.read_csv(f"{d}/train.csv", parse_dates=["datetime"])
cl = pd.read_csv(f"{d}/client.csv", parse_dates=["date"])
tr = tr[tr.is_consumption == 0].copy()
tr["dia"] = tr.datetime.dt.normalize()
cl["dia"] = cl.date + pd.Timedelta(days=2)
k = ["county", "is_business", "product_type"]
p = tr.merge(cl[k + ["dia", "installed_capacity"]], on=k + ["dia"])
p = p[p.installed_capacity > 0]
agg = p.groupby("datetime").agg(prod=("target", "sum"), cap=("installed_capacity", "sum"))
agg["kw"] = agg["prod"] / agg.cap

def corr(serie, tag):
    a = serie.reindex(agg.index)
    ok = a.notna() & agg.kw.notna()
    c0 = np.corrcoef(a[ok], agg.kw[ok])[0, 1]
    c1 = np.corrcoef(a[ok].clip(lower=0), agg.kw[ok])[0, 1]
    print(f"{tag}: n={ok.sum()} corr bruta={c0:.6f} truncada={c1:.6f} diferença={abs(c1 - c0):.6f}")

# previsão: horizonte 22–45h (relógio do alvo), média nacional das estações
f = fw[fw.hours_ahead.between(22, 45)]
# uma previsão por (estação, forecast_datetime): a rodada mais recente
f = f.sort_values("origin_datetime").groupby(["latitude", "longitude", "forecast_datetime"]).tail(1)
print("\nCorrelação radiação × produção por kW (média nacional; sem mapeamento por condado)")
corr(f.groupby("forecast_datetime").surface_solar_radiation_downwards.mean(), "previsão surface_solar_radiation_downwards")
corr(f.groupby("forecast_datetime").direct_solar_radiation.mean(), "previsão direct_solar_radiation")
corr(hw.groupby("datetime").shortwave_radiation.mean(), "histórico shortwave_radiation")
corr(hw.groupby("datetime").direct_solar_radiation.mean(), "histórico direct_solar_radiation")

# --- Diagnóstico complementar (não altera o critério): os negativos com vizinhança >50 são bordas do dia? ---
print("\nDiagnóstico: previsão direct_solar_radiation negativa com vizinhança >50")
df = fw.sort_values(["latitude", "longitude", "origin_datetime", "hours_ahead"]).reset_index(drop=True)
g = df.groupby(["latitude", "longitude", "origin_datetime"], sort=False)
ant, pro = g["direct_solar_radiation"].shift(1), g["direct_solar_radiation"].shift(-1)
neg = df.direct_solar_radiation < 0
sel = neg & (pd.concat([ant, pro], axis=1).max(axis=1) > 50)
menor = pd.concat([ant, pro], axis=1).min(axis=1)[sel]
print("n=%d | vizinho mais baixo ≤5 (borda de nascer/pôr do sol): %d | ambos vizinhos >50 (meio do dia): %d" % (
    sel.sum(), (menor <= 5).sum(), (menor > 50).sum()))
print("mês dos casos:", df.loc[sel, "forecast_datetime"].dt.month.value_counts().sort_index().to_dict())
print("valor da radiação no caso (p50 / máx magnitude): %.3f / %.3f" % ((-df.loc[sel, "direct_solar_radiation"]).median(), (-df.loc[sel, "direct_solar_radiation"]).max()))
print("casos de surface_solar_radiation_downwards com vizinhança >50:")
neg2 = df.surface_solar_radiation_downwards < 0
a2, p2 = g["surface_solar_radiation_downwards"].shift(1), g["surface_solar_radiation_downwards"].shift(-1)
s2 = neg2 & (pd.concat([a2, p2], axis=1).max(axis=1) > 50)
print(df.loc[s2, ["latitude", "longitude", "origin_datetime", "hours_ahead", "forecast_datetime", "surface_solar_radiation_downwards"]].assign(ant=a2[s2], pro=p2[s2]).to_string())
print("nulos da previsão:")
print(fw[fw.surface_solar_radiation_downwards.isna()][["latitude", "longitude", "origin_datetime", "hours_ahead", "forecast_datetime"]].to_string())
