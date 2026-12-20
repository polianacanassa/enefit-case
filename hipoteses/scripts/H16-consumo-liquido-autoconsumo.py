"""H16 — O consumo medido é líquido do autoconsumo? Passo EXPLICATIVO (radiação medida de D, só para entender o mecanismo).
Uso: python3 -I H16-consumo-liquido-autoconsumo.py <dir_dados>
Tempo medido, não é teste de modelo e não respeita o relógio de previsão (o desenho prevê assim).
Feriados da Estônia (abr–set) fixados no código: ver FERIADOS.
"""
import sys, pandas as pd, numpy as np
d = sys.argv[1]
FERIADOS = pd.to_datetime(["2022-04-15", "2022-04-17", "2022-05-01", "2022-06-05", "2022-06-23", "2022-06-24", "2022-08-20",
                           "2023-04-07", "2023-04-09", "2023-05-01", "2023-05-28"])
mp = pd.read_csv(f"{d}/weather_station_to_county_mapping.csv").dropna(subset=["county"])
mp["la"], mp["lo"] = mp.latitude.round(1), mp.longitude.round(1)
mp = mp[["la", "lo", "county"]].astype({"county": int})
hw0 = pd.read_csv(f"{d}/historical_weather.csv", parse_dates=["datetime"], usecols=["datetime", "latitude", "longitude", "temperature", "shortwave_radiation"])
hw0["la"], hw0["lo"] = hw0.latitude.round(1), hw0.longitude.round(1)
hw0 = hw0.merge(mp, on=["la", "lo"])
hw0 = hw0[hw0.datetime.dt.month.between(4, 9)]
hw0["dia"] = hw0.datetime.dt.normalize()
tr = pd.read_csv(f"{d}/train.csv", parse_dates=["datetime"])
cl = pd.read_csv(f"{d}/client.csv", parse_dates=["date"])
cl["dia"] = cl.date + pd.Timedelta(days=2)
k = ["county", "is_business", "product_type"]
trc = tr[(tr.is_consumption == 1) & tr.datetime.dt.month.between(4, 9)]

def diaria(df, h0, h1, col, nome):
    x = df[df.datetime.dt.hour.between(h0, h1)]
    r = x.groupby(["county", "dia"]).agg(**{nome: (col, "mean")}, n=("datetime", "nunique")).reset_index()
    return r[r.n == h1 - h0 + 1].drop(columns="n")

def roda(h0, h1, por_mes=False, verbose=False):
    """Consumo por ponto nas horas h0–h1; classe de radiação SEMPRE pela radiação medida de 10h–15h do mesmo dia."""
    rad = diaria(hw0, 10, 15, "shortwave_radiation", "rad")
    temp = diaria(hw0, h0, h1, "temperature", "temp")
    w = rad.merge(temp, on=["county", "dia"])
    c = trc[trc.datetime.dt.hour.between(h0, h1)].copy()
    c["dia"] = c.datetime.dt.normalize()
    c = c.merge(cl[k + ["dia", "eic_count", "installed_capacity"]], on=k + ["dia"])
    c = c[c.eic_count > 0]
    c["por_ponto"] = c.target / c.eic_count
    u = c.groupby(["prediction_unit_id", "county", "is_business", "dia"]).agg(
        cons=("por_ponto", "mean"), n=("por_ponto", "count"), cap_pp=("installed_capacity", "mean"), eic=("eic_count", "mean")).reset_index()
    u = u[u.n == h1 - h0 + 1]
    u["cap_pp"] = u.cap_pp / u.eic
    u = u.merge(w, on=["county", "dia"])
    u["tipo"] = np.where(u.dia.isin(FERIADOS), "feriado", np.where(u.dia.dt.dayofweek >= 5, "fim de semana", "útil"))
    u["mes"] = u.dia.dt.to_period("M").astype(str) if por_mes else "todos"
    q = w.groupby("county").rad.quantile([.25, .75]).unstack(); q.columns = ["q1", "q3"]
    u = u.join(q, on="county")
    u["grupo_rad"] = np.where(u.rad >= u.q3, "claro", np.where(u.rad <= u.q1, "nublado", ""))
    u = u[u.grupo_rad != ""]
    if verbose:
        print(f"unidade-dias: {len(u)} | unidades: {u.prediction_unit_id.nunique()} | dias: {u.dia.nunique()} | condados: {u.county.nunique()}")
        for tipo, x in u.groupby("tipo"):
            print(f"  {tipo}: unidade-dias={len(x)}, claro={(x.grupo_rad=='claro').sum()}, nublado={(x.grupo_rad=='nublado').sum()}")
    def efeito(off):
        v = u.copy(); v["faixa"] = np.floor((v.temp + off) / 4)
        g = v.groupby(["prediction_unit_id", "tipo", "mes", "faixa", "grupo_rad"]).cons.agg(["mean", "size"]).unstack("grupo_rad").dropna()
        g = g[(g[("size", "claro")] >= 3) & (g[("size", "nublado")] >= 3)]
        rel = g[("mean", "claro")] / g[("mean", "nublado")] - 1
        peso = np.minimum(g[("size", "claro")], g[("size", "nublado")])
        r = pd.DataFrame({"rel": rel, "peso": peso}).reset_index(); r["pw"] = r.rel * r.peso
        s = r.groupby("prediction_unit_id").agg(pw=("pw", "sum"), p=("peso", "sum"))
        return (s.pw / s.p).rename(f"ef{off}")
    ef = pd.concat([efeito(0), efeito(2)], axis=1)
    ef["efeito"] = ef.mean(axis=1)
    info = u.groupby("prediction_unit_id").agg(is_business=("is_business", "first"), cap_pp=("cap_pp", "mean"), cons=("cons", "mean"))
    return ef.join(info).dropna(subset=["efeito"])

def resume(df, nome):
    m = df.cap_pp.median()
    alto, baixo = df[df.cap_pp > m], df[df.cap_pp <= m]
    f = lambda x: np.average(x.efeito, weights=x.cons)
    print(f"  {nome}: n={len(df)}, geral={f(df)*100:+.1f}% (mediana {df.efeito.median()*100:+.1f}%, <0 em {(df.efeito<0).mean()*100:.0f}%) | "
          f"maior cap/ponto={f(alto)*100:+.1f}% | menor={f(baixo)*100:+.1f}% | razão={f(alto)/f(baixo):.2f} | "
          f"Spearman={df.efeito.rank().corr(df.cap_pp.rank()):+.2f}")

print("== PRINCIPAL (desenho): consumo 10h–15h, controles de temperatura (±2 °C), tipo de dia e unidade")
ef = roda(10, 15, verbose=True)
resume(ef, "todas"); resume(ef[ef.is_business == 0], "residenciais"); resume(ef[ef.is_business == 1], "empresas")
print("== SENSIBILIDADE 1 (fora do desenho): acrescenta o mês como controle")
ef = roda(10, 15, por_mes=True)
resume(ef, "todas"); resume(ef[ef.is_business == 0], "residenciais"); resume(ef[ef.is_business == 1], "empresas")
print("== SENSIBILIDADE 2 (placebo, fora do desenho): consumo 0h–4h, classe de radiação do mesmo dia (10h–15h)")
ef = roda(0, 4)
resume(ef, "todas"); resume(ef[ef.is_business == 0], "residenciais"); resume(ef[ef.is_business == 1], "empresas")
print("== SENSIBILIDADE 3 (placebo): consumo 20h–23h")
ef = roda(20, 23)
resume(ef, "todas"); resume(ef[ef.is_business == 0], "residenciais"); resume(ef[ef.is_business == 1], "empresas")
