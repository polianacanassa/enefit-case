"""H06 — Degraus mensais de capacidade e foto de D-2.
Uso: python3 -I H06-capacidade-degraus-mensais.py <dir_dados>
Parte B: natureza das quedas diárias de installed_capacity (dados). Parte A: rendimento normalizado nos dias 1–2 do mês
(foto de capacidade de D-2 e radiação PREVISTA, horizonte 22–45 h: respeita o relógio).
"""
import sys, pandas as pd, numpy as np
d = sys.argv[1]
k = ["county", "is_business", "product_type"]
cl = pd.read_csv(f"{d}/client.csv", parse_dates=["date"]).sort_values(k + ["date"])

# ---------------- Parte B ----------------
cl["delta"] = cl.groupby(k).installed_capacity.diff()
cl["gap"] = cl.groupby(k).date.diff().dt.days
b = cl[cl.gap == 1].copy()
quedas = b[b.delta < 0].copy()
altas = b[b.delta > 0].copy()
print("== PARTE B: quedas diárias de installed_capacity (dias consecutivos)")
print(f"quedas: {len(quedas)} | volume total: {-quedas.delta.sum():,.0f} kW | maior: {quedas.delta.min():,.0f} kW | altas: {len(altas)} ({altas.delta.sum():,.0f} kW)")
print("quedas no dia 1 do mês:", int((quedas.date.dt.day == 1).sum()), "| volume:", f"{-quedas[quedas.date.dt.day == 1].delta.sum():,.0f} kW")
# pareamento guloso: cada alta só serve uma queda; contrapartida = outro product_type, mesmo condado, is_business e data, alta dentro de ±10% da queda
pares = 0; vol_par = 0.0; n_par = 0
quedas["par"] = False
altas_grp = {key: g for key, g in altas.groupby(["county", "is_business", "date"])}
for key, g in quedas.groupby(["county", "is_business", "date"]):
    if key not in altas_grp:
        continue
    cand = altas_grp[key].copy(); cand["usada"] = False
    for idx, r in g.sort_values("delta").iterrows():  # maiores quedas primeiro
        m = abs(r.delta)
        ok = cand[(~cand.usada) & (cand.product_type != r.product_type) & (cand.delta.between(0.9 * m, 1.1 * m))]
        if len(ok):
            j = (ok.delta - m).abs().idxmin()
            cand.loc[j, "usada"] = True
            quedas.loc[idx, "par"] = True
vol = -quedas.delta
print(f"quedas com contrapartida (±10%, outro product_type, mesmo condado/is_business/data): {int(quedas.par.sum())} de {len(quedas)} ({quedas.par.mean()*100:.1f}% das quedas)")
print(f"fração do volume em kW com contrapartida: {vol[quedas.par].sum() / vol.sum() * 100:.1f}%  ({vol[quedas.par].sum():,.0f} de {vol.sum():,.0f} kW)")
for nome, sel in [("dia 1 do mês", quedas.date.dt.day == 1), ("demais dias", quedas.date.dt.day != 1)]:
    q = quedas[sel]; v = -q.delta
    print(f"  {nome}: n={len(q)}, volume={v.sum():,.0f} kW, com contrapartida={v[q.par].sum() / v.sum() * 100:.1f}% do volume")
# sensibilidade: sem a restrição de product_type diferente e com ±5% / ±20%
for tol in (0.05, 0.2):
    cnt = 0; v_ok = 0.0
    for key, g in quedas.groupby(["county", "is_business", "date"]):
        if key not in altas_grp: continue
        cand = altas_grp[key].copy(); cand["usada"] = False
        for idx, r in g.sort_values("delta").iterrows():
            m = abs(r.delta)
            ok = cand[(~cand.usada) & (cand.product_type != r.product_type) & (cand.delta.between((1 - tol) * m, (1 + tol) * m))]
            if len(ok):
                cand.loc[(ok.delta - m).abs().idxmin(), "usada"] = True; v_ok += m
    print(f"  sensibilidade tolerância ±{int(tol*100)}%: {v_ok / vol.sum() * 100:.1f}% do volume")

# ---------------- Parte A ----------------
print("\n== PARTE A: rendimento normalizado nos dias 1–2 vs vizinhos (março–setembro)")
mp = pd.read_csv(f"{d}/weather_station_to_county_mapping.csv").dropna(subset=["county"])
mp["la"], mp["lo"] = mp.latitude.round(1), mp.longitude.round(1)
mp = mp[["la", "lo", "county"]].astype({"county": int})
fw = pd.read_csv(f"{d}/forecast_weather.csv", parse_dates=["origin_datetime", "forecast_datetime"],
                 usecols=["latitude", "longitude", "origin_datetime", "hours_ahead", "forecast_datetime", "surface_solar_radiation_downwards", "cloudcover_total"])
fw = fw[fw.hours_ahead.between(22, 45)].sort_values("origin_datetime").groupby(["latitude", "longitude", "forecast_datetime"]).tail(1)
fw["la"], fw["lo"] = fw.latitude.round(1), fw.longitude.round(1)
fw = fw.merge(mp, on=["la", "lo"])
fw["rad"] = fw.surface_solar_radiation_downwards.clip(lower=0)
ch = fw.groupby(["county", "forecast_datetime"]).agg(rad=("rad", "mean"), nuv=("cloudcover_total", "mean")).reset_index()
ch["dia"] = ch.forecast_datetime.dt.normalize()
ch["h"] = ch.forecast_datetime.dt.hour
rd = ch.groupby(["county", "dia"]).agg(rad_dia=("rad", "sum"), n=("rad", "size")).reset_index()
nv = ch[ch.h.between(9, 16)].groupby(["county", "dia"]).nuv.mean().rename("nuv").reset_index()
rd = rd.merge(nv, on=["county", "dia"])
rd = rd[rd.n == 24]

tr = pd.read_csv(f"{d}/train.csv", parse_dates=["datetime"])
tr = tr[tr.is_consumption == 0].copy()
tr["dia"] = tr.datetime.dt.normalize()
prod = tr.groupby(["county", "is_business", "product_type", "dia"]).agg(prod=("target", "sum"), n=("target", "count")).reset_index()
prod = prod[prod.n == 24]
cl["dia_d2"] = cl.date + pd.Timedelta(days=2)   # foto de D-2 -> vale para o dia D
cap2 = cl[k + ["dia_d2", "installed_capacity"]].rename(columns={"dia_d2": "dia", "installed_capacity": "cap_d2"})
cap0 = cl[k + ["date", "installed_capacity"]].rename(columns={"date": "dia", "installed_capacity": "cap_d0"})   # diagnóstico (não disponível no relógio)
x = prod.merge(cap2, on=k + ["dia"]).merge(cap0, on=k + ["dia"], how="left")
cd = x.groupby(["county", "dia"]).agg(prod=("prod", "sum"), cap2=("cap_d2", "sum"), cap0=("cap_d0", "sum")).reset_index().merge(rd, on=["county", "dia"])
cd = cd[(cd.cap2 > 0) & (cd.rad_dia > 0) & (cd.cap0 > 0)]
cd["clara"] = cd.nuv < 0.4  # cloudcover_total da previsão é fração 0–1
cd["y2"] = cd["prod"] / cd.cap2 / cd.rad_dia
cd["y0"] = cd["prod"] / cd.cap0 / cd.rad_dia
cd["dm"] = cd.dia.dt.day
cd["mes"] = cd.dia.dt.to_period("M")
print("county-dias:", len(cd), "| claros (nuvens previstas <40%, 9h–16h):", int(cd.clara.sum()))

def grupo(row_mes, df):
    """dias 1–2 do mês vs. 25–31 do mês anterior e 3–7 do mesmo mês."""
    m = row_mes
    a = df[(df.mes == m) & (df.dm <= 2)]
    v = df[((df.mes == m) & df.dm.between(3, 7)) | ((df.mes == m - 1) & (df.dm >= 25))]
    return a, v

def wmean(df, col):
    return np.average(df[col], weights=df.cap2) if len(df) else np.nan

def teste(df, nome):
    linhas = []
    for m in sorted(df.mes.unique()):
        if not (3 <= m.month <= 9): continue
        a, v = grupo(m, df)
        if len(a) < 3 or len(v) < 3: continue
        linhas.append({"mes": str(m), "n_1_2": len(a), "n_viz": len(v),
                       "dif_D2": wmean(a, "y2") / wmean(v, "y2") - 1, "dif_D0": wmean(a, "y0") / wmean(v, "y0") - 1})
    t = pd.DataFrame(linhas)
    print(f"\n[{nome}] meses testados: {len(t)}")
    if len(t):
        print(t.assign(dif_D2=lambda z: (z.dif_D2 * 100).round(1), dif_D0=lambda z: (z.dif_D0 * 100).round(1)).to_string(index=False))
        sinal = np.sign(t.dif_D2)
        maj = max((sinal > 0).mean(), (sinal < 0).mean())
        print(f"  média da diferença (D-2): {t.dif_D2.mean()*100:+.2f}% | mediana {t.dif_D2.median()*100:+.2f}% | meses com |dif|>3%: {(t.dif_D2.abs() > .03).sum()} de {len(t)}"
              f" | sinal majoritário em {maj*100:.0f}% dos meses (negativo em {(sinal<0).mean()*100:.0f}%)")
        print(f"  diagnóstico com capacidade do próprio dia (D): média {t.dif_D0.mean()*100:+.2f}%, mediana {t.dif_D0.median()*100:+.2f}%")
        ef = (t.dif_D2 - t.dif_D0) * 100
        print(f"  efeito da defasagem de capacidade (dif com D-2 menos dif com D, p.p.): média {ef.mean():+.2f}, mediana {ef.median():+.2f}, positivo em {(ef > 0).sum()} de {len(ef)} meses")
        s2 = t[t.mes != "2023-03"]
        sg = np.sign(s2.dif_D2)
        print(f"  sem 2023-03 (outlier): média {s2.dif_D2.mean()*100:+.2f}%, mediana {s2.dif_D2.median()*100:+.2f}%, positivos {(sg > 0).sum()} de {len(s2)}")
    return t

t_clara = teste(cd[cd.clara], "dias de céu claro (previsão)")
t_todos = teste(cd, "todos os dias (sensibilidade)")
