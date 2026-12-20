"""H24 — Relação não linear entre consumo residencial e temperatura (com a duração do dia como controle).
Uso: <python com lightgbm e holidays> -I H24-consumo-temperatura-nao-linear.py <dir_dados>
Pré-registro (fixado antes de ver resultados):
  alvo = consumo diário por ponto de medição (eic_count de D-2) ÷ média da unidade no treino (inclinações saem em fração do consumo médio por °C);
  A = linear em graus-dia (base 15 °C: max(15−T, 0)) + duração do dia + fim de semana + feriado (biblioteca `holidays`);
  B = linear por partes com nós em −10, 0 e 10 °C (uma inclinação por faixa: <−10; −10 a 0; 0 a 10; >10) + os mesmos controles;
  duração do dia = horas entre nascer e pôr do sol pela data e pela latitude média do condado (fórmula astronômica simples);
  MAE: janelas fev, mar, abr e mai de 2023, treino congelado (dias até início−2), temperatura de D = previsão (média das 24 h do dia, condado), MAE em kWh por ponto e dia, agregado das janelas;
  inclinação por faixa: ajuste na amostra toda com a temperatura medida (histórico em hora local); a faixa <−10 °C precisa de pelo menos 15 dias.
Decisões aplicadas: histórico convertido para a hora local; radiação não entra neste teste.
"""
import sys, importlib.util, numpy as np, pandas as pd, holidays
spec = importlib.util.spec_from_file_location("comum", sys.argv[0].rsplit("/", 1)[0] + "/comum_nivel_b.py")
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
d = sys.argv[1]
FER = set(pd.Timestamp(k) for k in holidays.country_holidays("EE", years=[2021, 2022, 2023]).keys())
mp, todos = C.mapeamento(d)
hw, info = C.historico_local(d, ["temperature"])
print("conversão do histórico:", info)
fw = C.previsao_d1(d, ["temperature"])
tm_obs = hw.merge(mp, on=["la", "lo"]).groupby(["county", "datetime"]).temperature.mean().reset_index()
tm_prev = fw.merge(mp, on=["la", "lo"]).groupby(["county", "datetime"]).temperature.mean().reset_index()
def diaria(x, nome):
    x = x.assign(dia=x.datetime.dt.normalize()).groupby(["county", "dia"]).agg(**{nome: ("temperature", "mean")}, n=("temperature", "size")).reset_index()
    return x[x.n == 24].drop(columns="n")
dobs, dprev = diaria(tm_obs, "t_obs"), diaria(tm_prev, "t_prev")
nac_o = diaria(hw.groupby("datetime").temperature.mean().reset_index().assign(county=-1), "t_obs").drop(columns="county")
nac_p = diaria(fw.groupby("datetime").temperature.mean().reset_index().assign(county=-1), "t_prev").drop(columns="county")
lat = mp.merge(pd.read_csv(f"{d}/weather_station_to_county_mapping.csv").assign(la=lambda z: z.latitude.round(1), lo=lambda z: z.longitude.round(1))[["la", "lo", "latitude"]], on=["la", "lo"]).groupby("county").latitude.mean()
lat_media = float(lat.mean())

tr = pd.read_csv(f"{d}/train.csv", parse_dates=["datetime"])
cl = pd.read_csv(f"{d}/client.csv", parse_dates=["date"])
c = tr[(tr.is_consumption == 1) & (tr.is_business == 0) & tr.target.notna()].copy()
c["dia"] = c.datetime.dt.normalize(); cl["dia"] = cl.date + pd.Timedelta(days=2)
k = ["county", "is_business", "product_type"]
c = c.merge(cl[k + ["dia", "eic_count"]], on=k + ["dia"]); c = c[c.eic_count > 0]
u = c.groupby(["prediction_unit_id", "county", "dia"]).agg(cons=("target", "sum"), n=("target", "size"), eic=("eic_count", "first")).reset_index()
u = u[u.n == 24]; u["pp"] = u.cons / u.eic
for dfx, nome in ((dobs, "t_obs"), (dprev, "t_prev")):
    u = u.merge(dfx, on=["county", "dia"], how="left")
# condado 12 e dias sem temperatura de condado: média nacional
u = u.merge(nac_o.rename(columns={"t_obs": "t_obs_nac"}), on="dia", how="left").merge(nac_p.rename(columns={"t_prev": "t_prev_nac"}), on="dia", how="left")
u["t_obs"] = u.t_obs.fillna(u.t_obs_nac); u["t_prev"] = u.t_prev.fillna(u.t_prev_nac)
u = u.dropna(subset=["t_obs", "t_prev"])
doy = u.dia.dt.day_of_year.values
latr = np.radians(u.county.map(lat).fillna(lat_media).values)
decl = np.radians(23.44) * np.sin(2 * np.pi * (doy - 81) / 365)
u["duracao_dia"] = 24 / np.pi * np.arccos(np.clip(-np.tan(latr) * np.tan(decl), -1, 1))
u["fds"] = (u.dia.dt.day_of_week >= 5).astype(int); u["feriado"] = u.dia.isin(FER).astype(int)
print(f"residenciais: {u.prediction_unit_id.nunique()} unidades, {len(u)} unidade-dias, {u.dia.nunique()} dias; duração do dia de {u.duracao_dia.min():.1f} a {u.duracao_dia.max():.1f} h")
print("dias (condado-dia) com temperatura média <−10 °C:", int((dobs.t_obs < -10).sum()), "em", dobs[dobs.t_obs < -10].dia.nunique(), "dias distintos")

def X(df, col, modelo):
    T = df[col].values
    base = [np.ones(len(df)), df.duracao_dia.values, df.fds.values, df.feriado.values]
    if modelo == "A":
        f = [np.maximum(15 - T, 0)]
    elif modelo == "A10":      # sensibilidade (fora do critério): linear em graus-dia com base 10 °C, mesmo nó da faixa de B
        f = [np.maximum(10 - T, 0)]
    else:
        f = [T, np.maximum(T + 10, 0), np.maximum(T, 0), np.maximum(T - 10, 0)]
    return np.column_stack(base + f)

def ajusta(df, col, modelo):
    mu = df.groupby("prediction_unit_id").pp.mean()
    y = (df.pp / df.prediction_unit_id.map(mu)).values
    beta, *_ = np.linalg.lstsq(X(df, col, modelo), y, rcond=None)
    return beta, mu

# --- MAE em validação temporal ---
JAN = C.JANELAS_2023
res = []
for a, b in JAN:
    ini, fim = pd.Timestamp(a), pd.Timestamp(b)
    trn = u[u.dia < ini - pd.Timedelta(days=1)]; ts = u[(u.dia >= ini) & (u.dia < fim)]
    linha = dict(janela=a[:7], n=len(ts))
    for modelo in ("A", "B", "A10"):
        beta, mu = ajusta(trn, "t_obs", modelo)       # treino com temperatura medida (conhecida até D-2)
        pred = (X(ts, "t_prev", modelo) @ beta) * ts.prediction_unit_id.map(mu).values   # D com temperatura PREVISTA
        linha[f"mae_{modelo}"] = float(np.nanmean(np.abs(ts.pp.values - pred)))
        linha[f"n_{modelo}"] = int(np.isfinite(pred).sum())
    res.append(linha)
r = pd.DataFrame(res); r["ganho_pct"] = 100 * (1 - r.mae_B / r.mae_A); r["ganho_B_vs_A10_pct"] = 100 * (1 - r.mae_B / r.mae_A10)
pd.set_option("display.width", 200)
print("\n== MAE de consumo diário (kWh por ponto e dia): linear em graus-dia (A) contra faixas (B)")
print(r.round(3).to_string(index=False))
ag_A = np.average(r.mae_A, weights=r.n); ag_B = np.average(r.mae_B, weights=r.n)
print(f"agregado (ponderado pelo n das janelas): A={ag_A:.3f}, B={ag_B:.3f}, redução de B = {100*(1-ag_B/ag_A):+.2f}%  (critério: ≥3% confirma; <1% sustenta a refutação)")
ag_10 = np.average(r.mae_A10, weights=r.n)
print(f"sensibilidade (fora do critério): A10 (graus-dia com base 10 °C) = {ag_10:.3f}; B vs A10 = {100*(1-ag_B/ag_10):+.2f}%; A10 vs A = {100*(1-ag_10/ag_A):+.2f}%")

# --- inclinações por faixa, amostra toda, temperatura medida ---
print("\n== Inclinações por faixa (amostra toda; fração do consumo médio da unidade por °C)")
for modelo in ("A", "B"):
    beta, mu = ajusta(u, "t_obs", modelo)
    y = (u.pp / u.prediction_unit_id.map(mu)).values
    R2 = 1 - ((y - X(u, "t_obs", modelo) @ beta) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    print(f"modelo {modelo}: R²={R2:.3f} | coeficientes [const, duração do dia (por h), fim de semana, feriado, ...]: {np.round(beta[:4], 4).tolist()}")
    if modelo == "A":
        print(f"   inclinação em graus-dia: {beta[4]*100:+.2f}% do consumo médio por °C abaixo de 15 °C")
beta, mu = ajusta(u, "t_obs", "B")
s = {"< −10 °C": beta[4], "−10 a 0 °C": beta[4] + beta[5], "0 a 10 °C": beta[4] + beta[5] + beta[6], "> 10 °C": beta[4] + beta[5] + beta[6] + beta[7]}
print("modelo B, inclinação por faixa (% do consumo médio por °C):", {k2: round(v * 100, 2) for k2, v in s.items()})
n_dias = {"< −10 °C": int((dobs.t_obs < -10).sum()), "−10 a 0 °C": int(dobs.t_obs.between(-10, 0).sum()), "0 a 10 °C": int(dobs.t_obs.between(0, 10).sum()), "> 10 °C": int((dobs.t_obs > 10).sum())}
print("condado-dias por faixa:", n_dias)
s1, s3 = s["< −10 °C"], s["0 a 10 °C"]
print(f"diferença relativa entre a inclinação da faixa <−10 °C e a da faixa 0 a 10 °C: {100*abs(s1 - s3)/abs(s3):.1f}%  (critério: ≥30% confirma; <15% sustenta a refutação)")
# incerteza da inclinação: bootstrap por unidade
rng = np.random.default_rng(0)
unid = u.prediction_unit_id.unique(); difs = []
for _ in range(300):
    amostra = rng.choice(unid, len(unid), replace=True)
    b = pd.concat([u[u.prediction_unit_id == x] for x in amostra]); 
    bb, _ = ajusta(b, "t_obs", "B")
    a1, a3 = bb[4], bb[4] + bb[5] + bb[6]
    difs.append(100 * abs(a1 - a3) / abs(a3))
print("bootstrap por unidade (300 reamostragens): diferença relativa mediana %.1f%%, p5 %.1f%%, p95 %.1f%%" % (np.median(difs), np.percentile(difs, 5), np.percentile(difs, 95)))
