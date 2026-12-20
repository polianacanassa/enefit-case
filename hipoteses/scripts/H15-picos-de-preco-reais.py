"""H15 — Os picos de preço são eventos reais ou erro de dados?
Uso: python3 -I H15-picos-de-preco-reais.py <dir_dados>
Teste de dados (tempo medido). Hora em CET/CEST como no arquivo; +1 h dá a hora local da Estônia (decisão H27).
"""
import sys, pandas as pd, numpy as np
d = sys.argv[1]
p = pd.read_csv(f"{d}/electricity_prices.csv", parse_dates=["forecast_date"]).drop_duplicates("forecast_date").set_index("forecast_date").sort_index()
g = pd.read_csv(f"{d}/gas_prices.csv", parse_dates=["forecast_date"]).set_index("forecast_date")
s = p.euros_per_mwh
print(f"horas: {len(s)}  mín {s.min()}  mediana {s.median()}  máx {s.max()}")

# vizinhas: média das duas horas adjacentes na grade (se existirem)
viz = pd.concat([s.shift(1, freq="h"), s.shift(-1, freq="h")], axis=1).reindex(s.index).mean(axis=1)
dia = s.groupby(s.index.normalize()).mean()
med30 = dia.rolling(30, min_periods=15).median().shift(1)   # mediana móvel dos 30 dias anteriores (sem o próprio dia)
med30c = dia.rolling(30, min_periods=15, center=True).median()  # variante centrada (sensibilidade)
gm = g.assign(media=(g.lowest_price_per_mwh + g.highest_price_per_mwh) / 2).media

print("\n== Horas acima de 1.000 €/MWh")
alto = s[s > 1000]
rows = []
for t, v in alto.items():
    dn = t.normalize()
    r = dict(hora_CET=t, hora_local=t + pd.Timedelta(hours=1), preco=v, razao_vizinhas=v / viz[t],
             preco_medio_dia=dia[dn], mediana30=med30.get(dn), razao_dia_mediana30=dia[dn] / med30.get(dn, np.nan),
             razao_dia_mediana30_centrada=dia[dn] / med30c.get(dn, np.nan),
             gas_dia=gm.get(dn), gas_media_7d_anteriores=gm[(gm.index < dn) & (gm.index >= dn - pd.Timedelta(days=7))].mean())
    rows.append(r)
r = pd.DataFrame(rows)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(r.round(2).to_string(index=False))
if len(r):
    print("\ndias distintos:", r.hora_CET.dt.normalize().nunique())
    print("horas com razão dia/mediana30 ≥ 2:", int((r.razao_dia_mediana30 >= 2).sum()), "de", len(r))
    print("horas isoladas (preço > 5× média das vizinhas):", int((r.razao_vizinhas > 5).sum()))
    # contexto do dia do pico
    for dn in sorted(set(r.hora_CET.dt.normalize())):
        x = s[dn:dn + pd.Timedelta(hours=23)]
        print(f"\nperfil de {dn.date()} (hora CET → €/MWh):", {int(h): float(v) for h, v in zip(x.index.hour, x.values)})
        print("dias anteriores (preço médio diário):", dia[dn - pd.Timedelta(days=5):dn].round(1).to_dict().values())

print("\n== Horas com preço < 0 e = 0")
neg = s[s < 0]; zer = s[s == 0]
print("negativas:", len(neg), "| zero:", len(zer), "| zero ou negativo:", len(neg) + len(zer))
zz = s[s <= 0]
print("dias distintos:", zz.index.normalize().nunique())
print("distribuição por hora local (zero/neg):", dict(sorted(((int((h + 1) % 24), int(n)) for h, n in zz.index.hour.value_counts().items()))))
print("distribuição por mês:", dict(sorted(zz.index.month.value_counts().items())))
print("dia da semana (0=seg):", dict(sorted(zz.index.dayofweek.value_counts().items())))
if len(zz):
    print(zz.to_string())
    # preço do dia dessas horas comparado à mediana do dia
    print("preço médio do dia nesses dias:", dia.reindex(zz.index.normalize().unique()).round(1).to_dict())
