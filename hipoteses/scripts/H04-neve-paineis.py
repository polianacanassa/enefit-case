"""H04 — Zeros de produção ao meio-dia no inverno e neve acumulada sobre os painéis.
Uso: <python com lightgbm> -I H04-neve-paineis.py <dir_dados>
Pré-registro (fixado antes de ver resultados; só a distribuição da neve acumulada foi inspecionada para fixar o limiar):
  neve acumulada de D (por condado) = neve observada (`snowfall` do histórico, em cm, hora local) desde o dia seguinte ao último dia com temperatura
  máxima acima de 0 °C nos 7 dias anteriores (ou desde D-7 se não houve degelo) até D-1 10h, + neve prevista para D (`snowfall` da previsão, em m de
  água equivalente × 1000 = cm de neve, razão 10:1); a temperatura máxima do dia D-1 usa só as horas até 10h;
  "com neve acumulada" = neve acumulada ≥ 1,0 cm (sensibilidades: 0,2 e 3,0 cm);
  produção zero ao meio-dia = produção máxima entre 10h e 14h igual a zero (unidade×dia, nov–mar);
  razão de proporções poolada por Mantel-Haenszel nos decis da radiação prevista de D (soma de `surface_solar_radiation_downwards`, por condado e dia);
  Parte 2: modelo de produção com e sem o atributo, janelas dez/2022, jan/2023 e fev/2023 (inverno 2022–23), treino congelado, 3 sementes.
Decisões aplicadas: histórico convertido para a hora local; radiação prevista truncada em zero; modelo em nível com capacidade como atributo.
"""
import sys, importlib.util, numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("comum", sys.argv[0].rsplit("/", 1)[0] + "/comum_nivel_b.py")
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
d = sys.argv[1]
LIMIAR, N = 1.0, 7
mp, todos = C.mapeamento(d)
hw, info = C.historico_local(d, ["temperature", "snowfall"])
print("conversão do histórico:", info)
fw = C.previsao_d1(d)
# --- clima por condado e hora: observado (neve, temperatura) e previsto (neve, radiação) ---
ho = hw.merge(mp, on=["la", "lo"]).groupby(["county", "datetime"])[["temperature", "snowfall"]].mean().reset_index()
nac_h = hw.groupby("datetime")[["temperature", "snowfall"]].mean().reset_index()
for c in range(16):
    if c not in set(ho.county):
        ho = pd.concat([ho, nac_h.assign(county=c)], ignore_index=True)
cA, _ = C.clima_condado(fw, mp, todos, C.CLIMA, "A")
cA["snow_cm"] = cA.snowfall * 1000.0
cdia = cA.assign(dia=cA.datetime.dt.normalize()).groupby(["county", "dia"]).agg(snow_prev=("snow_cm", "sum"), rad_prev=("surface_solar_radiation_downwards", "sum"), nh=("datetime", "size")).reset_index()
cdia = cdia[cdia.nh == 24].drop(columns="nh")
print(f"neve prevista (cm de neve, 10:1): máx horário {cA.snow_cm.max():.2f}; neve observada máx horária {hw.snowfall.max():.2f} cm")

# --- neve acumulada por condado e dia ---
dias = pd.date_range("2021-09-02", "2023-05-31", freq="D")
linhas = []
for c, g in ho.groupby("county"):
    g = g.set_index("datetime").sort_index()
    idx = pd.date_range(g.index.min().normalize(), g.index.max().normalize() + pd.Timedelta(hours=23), freq="h")
    g = g.reindex(idx)
    sn = g.snowfall.fillna(0.0).values; tp = g.temperature.values
    t0 = idx[0]
    for D in dias:
        i_d = int((D - t0) / pd.Timedelta(hours=1))
        if i_d < 0 or i_d + 24 > len(idx):
            continue
        corte = i_d - 24 + 10                               # D-1 10h
        # dias D-7 .. D-1 e sua temperatura máxima (D-1 só até 10h)
        ultimo_degelo = None
        for k in range(1, N + 1):
            ini = i_d - 24 * k
            fim = ini + 24 if k > 1 else corte + 1
            if ini < 0: break
            tmax = np.nanmax(tp[ini:fim]) if np.isfinite(tp[ini:fim]).any() else np.nan
            if tmax > 0:
                ultimo_degelo = k; break
        inicio = i_d - 24 * ((ultimo_degelo - 1) if ultimo_degelo else N)   # dia seguinte ao degelo, ou D-7
        if ultimo_degelo == 1:
            acc = 0.0           # degelo em D-1: nada acumulado
        else:
            acc = float(sn[max(inicio, 0):corte + 1].sum())
        linhas.append((c, D, acc))
neve = pd.DataFrame(linhas, columns=["county", "dia", "acc_obs"]).merge(cdia, on=["county", "dia"], how="left")
neve["neve_ac"] = neve.acc_obs + neve.snow_prev.fillna(0.0)
inv_d = neve[neve.dia.dt.month.isin([11, 12, 1, 2, 3])]
print("\nneve acumulada (cm), condado-dias nov–mar: ", inv_d.neve_ac.describe(percentiles=[.25, .5, .75, .9]).round(2).to_dict())
print("fração de condado-dias com neve_ac ≥ 0,2 / 1,0 / 3,0 cm:", [round(float((inv_d.neve_ac >= x).mean()), 3) for x in (0.2, 1.0, 3.0)])

# --- Parte 1: zeros ao meio-dia ---
tr = pd.read_csv(f"{d}/train.csv", parse_dates=["datetime"])
p = tr[(tr.is_consumption == 0) & tr.datetime.dt.hour.between(10, 14) & tr.target.notna()].copy()
p["dia"] = p.datetime.dt.normalize()
ud = p.groupby(["prediction_unit_id", "county", "dia"]).agg(mx=("target", "max"), n=("target", "size")).reset_index()
ud = ud[(ud.n == 5) & ud.dia.dt.month.isin([11, 12, 1, 2, 3])]
ud["zero"] = (ud.mx == 0).astype(int)
ud = ud.merge(neve[["county", "dia", "neve_ac", "rad_prev"]], on=["county", "dia"], how="inner").dropna(subset=["rad_prev"])
ud["decil"] = pd.qcut(ud.rad_prev, 10, labels=False, duplicates="drop")
print(f"\nunidade-dias de nov–mar: {len(ud)}, com produção zero ao meio-dia: {int(ud.zero.sum())} ({ud.zero.mean()*100:.1f}%)")

def mh(df, lim):
    df = df.assign(com=(df.neve_ac >= lim).astype(int))
    num = den = 0.0; linhas = []
    for dec, g in df.groupby("decil"):
        a = ((g.com == 1) & (g.zero == 1)).sum(); b = ((g.com == 1) & (g.zero == 0)).sum()
        c = ((g.com == 0) & (g.zero == 1)).sum(); dd = ((g.com == 0) & (g.zero == 0)).sum()
        n = a + b + c + dd
        pc, ps = (a / (a + b) if a + b else np.nan), (c / (c + dd) if c + dd else np.nan)
        linhas.append(dict(decil=int(dec), n_com=int(a + b), n_sem=int(c + dd), prop_com=pc, prop_sem=ps, razao=(pc / ps if ps and ps > 0 else np.nan)))
        if n:
            num += a * (c + dd) / n; den += c * (a + b) / n
    return (num / den if den else np.nan), pd.DataFrame(linhas)

pd.set_option("display.width", 200)
for lim in (1.0, 0.2, 3.0):
    rr, tab = mh(ud, lim)
    print(f"\n== limiar de neve acumulada ≥ {lim} cm: razão de proporções (Mantel-Haenszel) = {rr:.2f}" + ("  <- principal" if lim == LIMIAR else ""))
    if lim == LIMIAR:
        print(tab.round(3).to_string(index=False))
        print("decis com razão ≥3:", int((tab.razao >= 3).sum()), "de", int(tab.razao.notna().sum()), "| razão ≥1,5:", int((tab.razao >= 1.5).sum()))
ud["com"] = (ud.neve_ac >= LIMIAR).astype(int)
print("\nproporção de zeros ao meio-dia: com neve %.3f | sem neve %.3f (bruta)" % (ud[ud.com == 1].zero.mean(), ud[ud.com == 0].zero.mean()))
# onde estão os zeros: regionais ou isolados?
z = ud[ud.zero == 1]
por_dia = z.groupby("dia").agg(unidades=("prediction_unit_id", "nunique"), condados=("county", "nunique"))
tot_un = ud.groupby("dia").prediction_unit_id.nunique()
por_dia["frac_unidades"] = por_dia.unidades / tot_un.reindex(por_dia.index)
print(f"\nzeros: {len(z)} unidade-dias em {len(por_dia)} dias; dias com zeros em ≥3 condados: {(por_dia.condados >= 3).sum()}; em ≥25% das unidades: {(por_dia.frac_unidades >= .25).sum()}")
top = z.groupby("prediction_unit_id").size().sort_values(ascending=False)
print("unidades com mais zeros:", top.head(6).to_dict(), "| unidades 3, 49 e 17:", int(top.reindex([3, 49, 17]).fillna(0).sum()), "de", len(z))
rr2, _ = mh(ud[~ud.prediction_unit_id.isin([3, 49, 17])], LIMIAR)
print(f"razão (Mantel-Haenszel) sem as unidades 3, 49 e 17: {rr2:.2f}")
ud["com"] = ud.com.astype(int)
print("zeros por condado e presença de neve (proporção):")
print(ud.groupby(["com"]).zero.agg(["size", "sum", "mean"]).round(3).to_string())

# --- Parte 2: efeito no MAE de produção no inverno 2022–23 ---
t = C.tabela(d, cA, C.CLIMA)
t = t[t.is_consumption == 0].copy()
t["dia"] = t.datetime.dt.normalize()
t = t.merge(neve[["county", "dia", "neve_ac"]], on=["county", "dia"], how="left")
t["neve_ac"] = t.neve_ac.fillna(0.0)
fa, fb = C.FEATS_BASE + C.CLIMA, C.FEATS_BASE + C.CLIMA + ["neve_ac"]
JAN = [("2022-12-01", "2023-01-01"), ("2023-01-01", "2023-02-01"), ("2023-02-01", "2023-03-01")]
linhas, eA, eB = [], [], []
for a, b in JAN:
    ini, fim = pd.Timestamp(a), pd.Timestamp(b)
    trn = t[t.datetime < ini - pd.Timedelta(days=1)]; ts = t[(t.datetime >= ini) & (t.datetime < fim)]
    pa, psa = C.ajusta_preve(trn, ts, fa); pb, psb = C.ajusta_preve(trn, ts, fb)
    ea, eb = np.abs(ts.target.values - pa), np.abs(ts.target.values - pb)
    eA.append(ea); eB.append(eb)
    linhas.append(dict(janela=a[:7], n=len(ts), mae_sem=ea.mean(), mae_com=eb.mean(), ganho_pct=100 * (1 - eb.mean() / ea.mean()),
                       sem_min=C.mae_por_semente(ts, psa).min(), sem_max=C.mae_por_semente(ts, psa).max()))
    C.log(f"{a[:7]}: sem={ea.mean():.3f} com={eb.mean():.3f}")
r = pd.DataFrame(linhas); print("\n== Parte 2: MAE de produção, sem e com o atributo de neve acumulada\n", r.round(3).to_string(index=False))
ea, eb = np.concatenate(eA).mean(), np.concatenate(eB).mean()
print(f"MAE agregado (dez–fev): sem={ea:.3f}, com={eb:.3f}, redução={100*(1-eb/ea):+.2f}%")
