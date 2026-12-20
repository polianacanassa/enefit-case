"""H27 — Alinhamento de hora dos preços por estrutura de calendário (hora faltante na troca de horário).
Uso: python3 -I H27-alinhamento-hora-precos.py <dir_dados>
Teste de dados (tempo medido), sem modelo nem correlação.
"""
import sys, pandas as pd, numpy as np
d = sys.argv[1]
pr = pd.read_csv(f"{d}/electricity_prices.csv", parse_dates=["forecast_date", "origin_date"])
fw = pd.read_csv(f"{d}/forecast_weather.csv", parse_dates=["forecast_datetime"], usecols=["forecast_datetime"])
hw = pd.read_csv(f"{d}/historical_weather.csv", parse_dates=["datetime"], usecols=["datetime"])
tr = pd.read_csv(f"{d}/train.csv", parse_dates=["datetime"], usecols=["datetime", "target"])
H = pd.Timedelta(hours=1)
bases = {"preços": pd.DatetimeIndex(pr.forecast_date.unique()), "previsão": pd.DatetimeIndex(fw.forecast_datetime.unique()),
         "histórico": pd.DatetimeIndex(hw.datetime.unique()), "alvo (timestamps)": pd.DatetimeIndex(tr.datetime.unique())}
nulo = pd.DatetimeIndex(tr[tr.target.isna()].datetime.unique())
primavera = ["2022-03-27", "2023-03-26"]; outono = ["2021-10-31", "2022-10-30"]

print("== (1) Hora faltante nos dias de troca da primavera (horas 0–23 ausentes)")
for dia in primavera:
    linha = {}
    for n, ix in bases.items():
        x = ix[ix.normalize() == dia]
        linha[n] = sorted(set(range(24)) - set(x.hour))
    linha["alvo: horas com target nulo"] = sorted(set(nulo[nulo.normalize() == dia].hour))
    print(dia, linha)

print("\n== (2) Horas ausentes contra a grade horária completa, em todo o período de cada base")
fal = {}
for n, ix in bases.items():
    grade = pd.date_range(ix.min(), ix.max(), freq="h")
    fal[n] = grade.difference(ix)
    print(f"{n:18s} faixa {ix.min()} → {ix.max()} | horas ausentes: {len(fal[n])}", [str(x) for x in fal[n]][:6])
# o alvo e o histórico terminam antes/depois da previsão: comparar só dentro da faixa comum dos preços e da previsão
lo, hi = max(bases["preços"].min(), bases["previsão"].min()), min(bases["preços"].max(), bases["previsão"].max())
print(f"\nfaixa comum preços × previsão: {lo} → {hi}")

print("\n== (3) Coincidência das horas ausentes dos preços (deslocados em s) com as da previsão")
prev_f = set(x for x in fal["previsão"] if lo <= x <= hi)
for s in (-1, 0, 1):
    desloc = set(x + s * H for x in fal["preços"] if lo <= x + s * H <= hi)
    print(f"s={s:+d}: ausentes dos preços (deslocados) {sorted(str(x) for x in desloc)} | coincidem com a previsão: {len(desloc & prev_f)} de {len(desloc)} | previsão ausente: {sorted(str(x) for x in prev_f)}")
# a mesma conta contra o alvo (horas com target nulo)
nul_f = set(nulo[(nulo >= lo) & (nulo <= hi)])
print("horas com alvo nulo (todas as horas de troca):", sorted(str(x) for x in nul_f))
for s in (-1, 0, 1):
    desloc = set(x + s * H for x in fal["preços"] if lo <= x + s * H <= hi)
    print(f"s={s:+d}: horas ausentes dos preços (deslocadas) dentro do conjunto de alvo nulo: {len(desloc & nul_f)} de {len(desloc)}")

print("\n== (4) Outono (descritivo): linhas, duplicatas e continuidade entre 00h e 05h")
for dia in outono:
    print(f"\n{dia}")
    for n, ix in bases.items():
        x = ix[ix.normalize() == dia]
        print(f"  {n:18s} timestamps distintos={len(x)}, horas={sorted(set(x.hour))[:8]}…")
    p = pr[pr.forecast_date.dt.normalize() == dia]
    print(f"  preços: linhas={len(p)}, forecast_date duplicado={int(p.forecast_date.duplicated().sum())}, origin_date duplicado={int(p.origin_date.duplicated().sum())}")
    print(p[p.forecast_date.dt.hour.between(0, 5)][["forecast_date", "euros_per_mwh", "origin_date", "data_block_id"]].to_string(index=False))
    f = pd.DataFrame({"dt": bases["previsão"][bases["previsão"].normalize() == dia]})
    print("  previsão: linhas por forecast_datetime em 0–5h:", fw[fw.forecast_datetime.dt.normalize() == dia].groupby(fw.forecast_datetime.dt.hour).size().loc[0:5].to_dict())
    print("  alvo: linhas por hora em 0–5h:", pd.Series(tr[tr.datetime.dt.normalize() == dia].datetime.dt.hour).value_counts().sort_index().loc[0:5].to_dict(), "| nulos:", int(((tr.datetime.dt.normalize() == dia) & tr.target.isna()).sum()))
# blocos: linhas por data_block_id nos dias de troca
print("\nlinhas por data_block_id dos preços nos dias de troca:", pr[pr.forecast_date.dt.normalize().isin(pd.to_datetime(primavera + outono))].groupby(pr.forecast_date.dt.normalize()).data_block_id.agg(["nunique", "size"]).to_dict("index"))
