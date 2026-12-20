"""H02 — Convenções de tempo: preços em CET/CEST? DST tratado de forma consistente entre as bases?
Uso: python3 -I H02-convencoes-tempo-precos-dst.py <dir_dados>
Teste de dados (tempo medido).
"""
import sys, pandas as pd, numpy as np
d = sys.argv[1]
pr = pd.read_csv(f"{d}/electricity_prices.csv", parse_dates=["forecast_date", "origin_date"])
tr = pd.read_csv(f"{d}/train.csv", parse_dates=["datetime"])
hw = pd.read_csv(f"{d}/historical_weather.csv", parse_dates=["datetime"], usecols=["datetime", "latitude", "longitude"])
fw = pd.read_csv(f"{d}/forecast_weather.csv", parse_dates=["origin_datetime", "forecast_datetime"], usecols=["origin_datetime", "forecast_datetime", "hours_ahead", "latitude", "longitude"])

print("== Marco externo: 4.000 €/MWh em 2022-08-17 (regulador: 18h–19h locais EEST)")
dia = pr[pr.forecast_date.dt.normalize() == "2022-08-17"]
print(dia[dia.euros_per_mwh >= 1000][["forecast_date", "euros_per_mwh", "origin_date", "data_block_id"]].to_string())
print("máx global de preço:", pr.euros_per_mwh.max(), "em", pr.loc[pr.euros_per_mwh.idxmax(), "forecast_date"])
print("horas com ≥3.999 €/MWh em todo o arquivo:", pr[pr.euros_per_mwh >= 3999].forecast_date.dt.strftime("%Y-%m-%d %H:%M").tolist())
print("preços de 2022-08-17 por hora (16h–21h):")
print(dia[dia.forecast_date.dt.hour.between(16, 21)][["forecast_date", "euros_per_mwh"]].to_string())

print("\n== Perfil horário: preço médio × consumo agregado, por deslocamento do preço")
cons = tr[tr.is_consumption == 1].groupby("datetime").target.sum()
prof_c = cons.groupby(cons.index.hour).mean()
for per, (a, b) in {"todo o período": ("2021-09-01", "2023-05-31"), "inverno 21-22 (nov–fev)": ("2021-11-01", "2022-02-28")}.items():
    p = pr[(pr.forecast_date >= a) & (pr.forecast_date <= pd.Timestamp(b) + pd.Timedelta(hours=23))]
    c = cons[(cons.index >= a) & (cons.index <= pd.Timestamp(b) + pd.Timedelta(hours=23))]
    pc = c.groupby(c.index.hour).mean()
    out = []
    for s in (-1, 0, 1):
        pp = p.assign(h=(p.forecast_date + pd.Timedelta(hours=s)).dt.hour).groupby("h").euros_per_mwh.mean()
        out.append(f"s={s:+d}: corr={np.corrcoef(pp.sort_index(), pc.sort_index())[0, 1]:.4f}")
    print(per, "|", " | ".join(out))
print("hora do pico do consumo agregado:", int(prof_c.idxmax()), "| hora do pico de preço:",
      int(pr.groupby(pr.forecast_date.dt.hour).euros_per_mwh.mean().idxmax()))
print("perfil médio de preço por hora:", pr.groupby(pr.forecast_date.dt.hour).euros_per_mwh.mean().round(1).to_dict())
print("perfil médio de consumo por hora:", prof_c.round(0).to_dict())

print("\n== Horas por dia nos dias de troca (contagem de timestamps distintos)")
dst = ["2021-10-31", "2022-03-27", "2022-10-30", "2023-03-26"]
def horas(s):
    s = pd.Series(pd.to_datetime(s.unique()))
    return s.groupby(s.dt.normalize()).size()
bases = {"alvo (train)": horas(tr.datetime), "preços": horas(pr.forecast_date),
         "histórico": horas(hw.datetime), "previsão (forecast_datetime)": horas(fw.forecast_datetime)}
rows = {}
for dd in dst:
    rows[dd] = {n: int(b.get(pd.Timestamp(dd), 0)) for n, b in bases.items()}
print(pd.DataFrame(rows).T.to_string())
print("\nHoras faltantes (horas 0..23 ausentes) em cada dia de troca:")
for nome, col in [("alvo", tr.datetime), ("preços", pr.forecast_date), ("histórico", hw.datetime), ("previsão", fw.forecast_datetime)]:
    for dd in dst:
        x = pd.Series(pd.to_datetime(col.unique()))
        x = x[x.dt.normalize() == dd]
        falta = sorted(set(range(24)) - set(x.dt.hour))
        dup = int(x.duplicated().sum())
        print(f"  {nome:10s} {dd}: faltam horas {falta}; n={len(x)}")
print("\nDias com ≠24 horas nos preços:")
h = horas(pr.forecast_date); print(h[h != 24].to_dict())
print("Dias com ≠24 horas no alvo:")
h = horas(tr.datetime); print(h[h != 24].to_dict())
print("Dias com ≠24 horas no histórico:")
h = horas(hw.datetime); print(h[h != 24].to_dict())
print("Dias com ≠24 horas na previsão (forecast_datetime):")
h = horas(fw.forecast_datetime); print(h[h != 24].to_dict())
print("origin_datetime: horas distintas em dias de troca:")
o = pd.Series(pd.to_datetime(fw.origin_datetime.unique()))
for dd in dst:
    print("  ", dd, sorted(o[o.dt.normalize() == dd].dt.hour.unique().tolist()))
print("alvo ausente por hora no total (linhas do train faltando por (hora,dia) completa?): horas do dia dos buracos no alvo")
full = pd.date_range(tr.datetime.min(), tr.datetime.max(), freq="h")
falt = full.difference(pd.DatetimeIndex(tr.datetime.unique()))
print(len(falt), [str(x) for x in falt])
fp = pd.date_range(pr.forecast_date.min(), pr.forecast_date.max(), freq="h").difference(pd.DatetimeIndex(pr.forecast_date))
print("preços ausentes:", len(fp), [str(x) for x in fp])

print("\n== Linhas do alvo por hora nos dias de troca (conta de linhas em torno das 3h)")
for dd in dst:
    x = tr[tr.datetime.dt.normalize() == dd].groupby(tr.datetime.dt.hour).size()
    print(" ", dd, {int(h): int(x.get(h, 0)) for h in (1, 2, 3, 4, 5)})

print("\n== Alvo nulo (NaN) por dia e hora")
n = tr[tr.target.isna()]
print("total de NaN:", len(n), "|", {f"{k[0]} {k[1]:02d}h": int(v) for k, v in n.groupby([n.datetime.dt.date, n.datetime.dt.hour]).size().items()})
