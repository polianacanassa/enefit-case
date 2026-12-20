"""H01 — Alinhamento de hora entre clima e alvo: deslocar a radiação de −3 a +3 h melhora a correlação?
Uso: python3 -I H01-fuso-horario-clima.py <dir_dados>
Tempo medido (teste de atributo de alinhamento, não de previsão); o horizonte 22–45 h da previsão segue o relógio.
Convenção: deslocamento s = parear o alvo em t com a radiação em t+s.
"""
import sys, pandas as pd, numpy as np
d = sys.argv[1]
mp = pd.read_csv(f"{d}/weather_station_to_county_mapping.csv").dropna(subset=["county"])
mp["la"], mp["lo"] = mp.latitude.round(1), mp.longitude.round(1)
mp = mp[["la", "lo", "county"]].astype({"county": int})

def com_condado(df):
    df["la"], df["lo"] = df.latitude.round(1), df.longitude.round(1)
    return df.merge(mp, on=["la", "lo"])

# --- radiação por condado e hora ---
fw = pd.read_csv(f"{d}/forecast_weather.csv", parse_dates=["origin_datetime", "forecast_datetime"],
                 usecols=["latitude", "longitude", "origin_datetime", "hours_ahead", "forecast_datetime", "surface_solar_radiation_downwards"])
fw = fw[fw.hours_ahead.between(22, 45)].sort_values("origin_datetime")
fw = fw.groupby(["latitude", "longitude", "forecast_datetime"]).tail(1)  # rodada mais recente por estação e hora-alvo
fw = com_condado(fw)
rad_prev = fw.groupby(["county", "forecast_datetime"]).surface_solar_radiation_downwards.mean().rename("rad")
rad_prev.index.names = ["county", "datetime"]
hw = pd.read_csv(f"{d}/historical_weather.csv", parse_dates=["datetime"], usecols=["latitude", "longitude", "datetime", "shortwave_radiation"])
hw = com_condado(hw)
rad_med = hw.groupby(["county", "datetime"]).shortwave_radiation.mean().rename("rad")

# --- produção por kW por condado e hora ---
tr = pd.read_csv(f"{d}/train.csv", parse_dates=["datetime"])
tr = tr[tr.is_consumption == 0].copy()
tr["dia"] = tr.datetime.dt.normalize()
cl = pd.read_csv(f"{d}/client.csv", parse_dates=["date"])
cl["dia"] = cl.date + pd.Timedelta(days=2)
k = ["county", "is_business", "product_type"]
p = tr.merge(cl[k + ["dia", "installed_capacity"]], on=k + ["dia"])
p = p[p.installed_capacity > 0]
ch = p.groupby(["county", "datetime"]).agg(prod=("target", "sum"), cap=("installed_capacity", "sum"))
ch["kw"] = ch["prod"] / ch.cap
kw = ch.kw

def deslocada(rad, s):
    r = rad.copy().reset_index()
    r["datetime"] = r["datetime"] - pd.Timedelta(hours=s)  # valor em t+s passa a valer em t
    return r.set_index(["county", "datetime"]).rad

regimes = {
    "inverno": (lambda m: m.isin([11, 12, 1, 2]), {"2021–22": ("2021-11-01", "2022-02-28"), "2022–23": ("2022-11-01", "2023-02-28")}),
    "verão": (lambda m: m.isin([4, 5, 6, 7, 8, 9]), {"2022": ("2022-04-01", "2022-09-30"), "2023 (abr–mai)": ("2023-04-01", "2023-09-30")}),
}
bases = {"previsão": rad_prev, "medido": rad_med}
SHIFTS = range(-3, 4)
res = {}
for bn, rad in bases.items():
    for rn, (fm, anos) in regimes.items():
        for an, (a, b) in anos.items():
            for fixo in (False, True):
                cors = {}
                base0 = kw.to_frame().join(rad.rename("r0"))
                for s in SHIFTS:
                    j = kw.to_frame().join(deslocada(rad, s).rename("r"))
                    j = j.join(rad.rename("r0"))
                    dt = j.index.get_level_values("datetime")
                    sel = fm(dt.month) & (dt >= a) & (dt <= pd.Timestamp(b) + pd.Timedelta(hours=23))
                    j = j[sel].dropna(subset=["kw", "r"])
                    j = j[j.r0 > 0] if fixo else j[j.r > 0]
                    cors[s] = np.corrcoef(j.r, j.kw)[0, 1] if len(j) > 10 else np.nan
                c = pd.Series(cors)
                melhor = c.idxmax()
                if melhor != 0 and c[melhor] - c[0] < 0.01:
                    melhor_regra = 0
                else:
                    melhor_regra = melhor
                res[(bn, rn, an, "amostra fixa" if fixo else "radiação positiva")] = (c, melhor, melhor_regra)

for (bn, rn, an, am), (c, melhor, mr) in res.items():
    print(f"{bn:9s} {rn:8s} {an:15s} [{am:17s}] melhor bruto={melhor:+d} melhor pela regra={mr:+d} | " +
          " ".join(f"{s:+d}:{c[s]:.4f}" for s in SHIFTS))
