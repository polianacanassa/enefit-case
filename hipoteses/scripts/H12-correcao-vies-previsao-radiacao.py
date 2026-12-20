"""H12 — Viés da previsão de radiação (22–45 h) e correção com observações até D-2.
Uso: <python com lightgbm> -I H12-correcao-vies-previsao-radiacao.py <dir_dados>
Parte 1 (viés): previsão `surface_solar_radiation_downwards` contra `shortwave_radiation` observado (histórico convertido para a hora local),
  por ponto, horas de dia (observação >0 ou previsão >0), média do ano inteiro; também por mês.
Parte 2 (correção + modelo de PRODUÇÃO, relógio de D-1 11h). Pré-registro:
  fator multiplicativo por estação e hora do dia = soma observada ÷ soma prevista nos 30 dias anteriores a D-1 (dias D-31 a D-2, mínimo 15 pares),
  limitado a [0,5; 2]; aplicado às duas colunas de radiação da previsão; só usa dias ≤ D-2 (nada de D-1 nem de D);
  janelas fev–mai/2023, treino congelado no início de cada janela, LightGBM, 3 sementes; MAE de produção agregado das 4 janelas.
"""
import sys, importlib.util, numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("comum", sys.argv[0].rsplit("/", 1)[0] + "/comum_nivel_b.py")
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
d = sys.argv[1]
mp, todos = C.mapeamento(d)
fw = C.previsao_d1(d)
hw, info = C.historico_local(d, ["shortwave_radiation"])
print("conversão do histórico (decisão 1):", info)
pares = fw[["la", "lo", "datetime", "surface_solar_radiation_downwards"]].merge(hw[["la", "lo", "datetime", "shortwave_radiation"]], on=["la", "lo", "datetime"])
pares = pares.rename(columns={"surface_solar_radiation_downwards": "prev", "shortwave_radiation": "obs"})
print("pares previsão×observação:", len(pares), "| pontos:", pares[["la", "lo"]].drop_duplicates().shape[0])

# verificação do alinhamento (histórico já convertido): correlação por deslocamento do observado
for rotulo, h in (("histórico convertido", hw), ):
    nac_o = h.groupby("datetime").shortwave_radiation.mean()
    nac_p = fw.groupby("datetime").surface_solar_radiation_downwards.mean()
    r = {}
    for s in (-1, 0, 1):
        o = nac_o.copy(); o.index = o.index - pd.Timedelta(hours=s)
        j = pd.concat([nac_p, o], axis=1, keys=["p", "o"]).dropna()
        j = j[(j.p > 0) | (j.o > 0)]
        r[s] = round(float(np.corrcoef(j.p, j.o)[0, 1]), 4)
    print("correlação previsão × observado, média nacional, observado deslocado em s:", r)

# diagnóstico da conversão da decisão 1: alinhamento previsão × observado por estação do ano, com e sem a conversão (fora do critério)
bruto = pd.read_csv(f"{d}/historical_weather.csv", parse_dates=["datetime"], usecols=["datetime", "shortwave_radiation"]).groupby("datetime").shortwave_radiation.mean()
conv = hw.groupby("datetime").shortwave_radiation.mean()
nac_p = fw.groupby("datetime").surface_solar_radiation_downwards.mean()
print("\ncorrelação previsão × observado por estação (observado deslocado em s), com rótulo original e com hora local convertida:")
for nome, meses in (("inverno nov–fev", [11, 12, 1, 2]), ("verão abr–set", [4, 5, 6, 7, 8, 9])):
    for rot, serie in (("rótulo original", bruto), ("convertido", conv)):
        r = {}
        for sh in (-1, 0, 1):
            o = serie.copy(); o.index = o.index - pd.Timedelta(hours=sh)
            j = pd.concat([nac_p, o], axis=1, keys=["p", "o"]).dropna()
            j = j[j.index.month.isin(meses) & ((j.p > 0) | (j.o > 0))]
            r[sh] = round(float(np.corrcoef(j.p, j.o)[0, 1]), 4)
        print(f"  {nome:16s} {rot:16s}: {r}")
print("\n== Parte 1: viés da previsão de radiação em horas de dia")
dia = pares[(pares.obs > 0) | (pares.prev > 0)].copy()
mapeados = mp[["la", "lo"]].drop_duplicates()
dia = dia.merge(mapeados.assign(mapeado=True), on=["la", "lo"], how="left")
dia["mapeado"] = dia.mapeado.fillna(False)
por_ponto = dia.groupby(["la", "lo", "mapeado"]).agg(prev=("prev", "mean"), obs=("obs", "mean"), n=("obs", "size")).reset_index()
por_ponto["vies_pct"] = 100 * (por_ponto.prev - por_ponto.obs) / por_ponto.obs
for nome, sel in (("pontos mapeados a condado (49)", por_ponto.mapeado), ("todos os 112 pontos", por_ponto.mapeado | ~por_ponto.mapeado)):
    p = por_ponto[sel]
    print(f"{nome}: n={len(p)} | viés relativo médio={p.vies_pct.mean():+.2f}% (mín {p.vies_pct.min():+.1f}%, máx {p.vies_pct.max():+.1f}%)"
          f" | |viés|>10%: {int((p.vies_pct.abs() > 10).sum())} ({(p.vies_pct.abs() > 10).mean()*100:.0f}%) | |viés|<5%: {int((p.vies_pct.abs() < 5).sum())} ({(p.vies_pct.abs() < 5).mean()*100:.0f}%)")
dia["mes"] = dia.datetime.dt.month
dia["hora"] = dia.datetime.dt.hour
m = dia.groupby("mes").agg(prev=("prev", "mean"), obs=("obs", "mean"))
m["vies_pct"] = 100 * (m.prev - m.obs) / m.obs
print("\nviés relativo por mês (todos os pontos, horas de dia):", m.vies_pct.round(1).to_dict())
h = dia.groupby("hora").agg(prev=("prev", "mean"), obs=("obs", "mean")); h["vies_pct"] = 100 * (h.prev - h.obs) / h.obs
print("viés relativo por hora do dia:", h.vies_pct.round(1).to_dict())
# por ponto e mês: fração de células |viés|>10%
pm = dia.groupby(["la", "lo", "mes"]).agg(prev=("prev", "mean"), obs=("obs", "mean"), n=("obs", "size")).reset_index()
pm = pm[pm.n >= 50]; pm["vies_pct"] = 100 * (pm.prev - pm.obs) / pm.obs
print(f"ponto×mês: células com |viés|>10%: {(pm.vies_pct.abs() > 10).mean()*100:.0f}% ; |viés|<5%: {(pm.vies_pct.abs() < 5).mean()*100:.0f}% (n={len(pm)})")

print("\n== Parte 2: correção com observações ≤ D-2 e efeito no MAE de produção")
est = pares[["la", "lo"]].drop_duplicates().reset_index(drop=True).reset_index().rename(columns={"index": "s"})
pares = pares.merge(est, on=["la", "lo"])
pares["dia"] = pares.datetime.dt.normalize(); pares["hora"] = pares.datetime.dt.hour
d0, d1 = pares.dia.min(), pares.dia.max()
ndias = (d1 - d0).days + 1
S = len(est)
O = np.zeros((S, 24, ndias)); P = np.zeros((S, 24, ndias)); N = np.zeros((S, 24, ndias))
di = (pares.dia - d0).dt.days.values
np.add.at(O, (pares.s.values, pares.hora.values, di), pares.obs.values)
np.add.at(P, (pares.s.values, pares.hora.values, di), pares.prev.values)
np.add.at(N, (pares.s.values, pares.hora.values, di), 1.0)
cO, cP, cN = (np.concatenate([np.zeros((S, 24, 1)), np.cumsum(x, axis=2)], axis=2) for x in (O, P, N))
K = np.ones((S, 24, ndias))
for t in range(ndias):
    hi = t - 2            # último dia usado: D-2
    lo = t - 31           # primeiro dia usado: D-31
    if hi < 0:
        continue
    lo = max(lo, 0)
    so = cO[:, :, hi + 1] - cO[:, :, lo]; sp = cP[:, :, hi + 1] - cP[:, :, lo]; sn = cN[:, :, hi + 1] - cN[:, :, lo]
    ok = (sn >= 15) & (sp > 1.0)
    K[:, :, t] = np.where(ok, np.clip(so / np.where(sp > 0, sp, 1), 0.5, 2.0), 1.0)
print("fator de correção: mediana %.3f | p5 %.3f | p95 %.3f | fração =1 (sem correção): %.2f" % (
    np.median(K[:, 6:18]), np.percentile(K[:, 6:18], 5), np.percentile(K[:, 6:18], 95), (K == 1).mean()))
fc = fw.merge(est, on=["la", "lo"], how="left")
fc["dia"] = fc.datetime.dt.normalize(); fc["hora"] = fc.datetime.dt.hour
ix = (fc.dia - d0).dt.days.values
okk = (ix >= 0) & (ix < ndias) & fc.s.notna().values
kk = np.ones(len(fc)); kk[okk] = K[fc.s.values[okk].astype(int), fc.hora.values[okk], ix[okk]]
fcorr = fw.copy()
for c in C.RAD:
    fcorr[c] = fcorr[c].values * kk
# diagnóstico: erro da radiação (previsão vs observado) no período de teste, bruta e corrigida
tst = fw[["la", "lo", "datetime", "surface_solar_radiation_downwards"]].assign(corr=fcorr.surface_solar_radiation_downwards.values).merge(
    hw[["la", "lo", "datetime", "shortwave_radiation"]], on=["la", "lo", "datetime"])
tst = tst[(tst.datetime >= "2023-02-01") & ((tst.shortwave_radiation > 0) | (tst.surface_solar_radiation_downwards > 0))]
print("radiação, fev–mai/2023, horas de dia: MAE bruta=%.2f, corrigida=%.2f W/m² | viés bruto=%+.2f, corrigido=%+.2f" % (
    (tst.surface_solar_radiation_downwards - tst.shortwave_radiation).abs().mean(), (tst["corr"] - tst.shortwave_radiation).abs().mean(),
    (tst.surface_solar_radiation_downwards - tst.shortwave_radiation).mean(), (tst["corr"] - tst.shortwave_radiation).mean()))

cA_raw, _ = C.clima_condado(fw, mp, todos, C.CLIMA, "A")
cA_cor, _ = C.clima_condado(fcorr, mp, todos, C.CLIMA, "A")
tabs = {"bruta": C.tabela(d, cA_raw, C.CLIMA), "corrigida": C.tabela(d, cA_cor, C.CLIMA)}
feats = C.FEATS_BASE + C.CLIMA
tabs = {k: t[t.is_consumption == 0] for k, t in tabs.items()}
linhas, errs = [], {k: [] for k in tabs}
for a, b in C.JANELAS_2023:
    ini, fim = pd.Timestamp(a), pd.Timestamp(b)
    for v, t in tabs.items():
        trn = t[t.datetime < ini - pd.Timedelta(days=1)]; ts = t[(t.datetime >= ini) & (t.datetime < fim)]
        p, ps = C.ajusta_preve(trn, ts, feats)
        e = np.abs(ts.target.values - p); errs[v].append(e)
        sm = C.mae_por_semente(ts, ps)
        linhas.append(dict(janela=a[:7], versao=v, n=len(ts), mae=e.mean(), sem_min=sm.min(), sem_max=sm.max()))
        C.log(f"{a[:7]} {v}: MAE={e.mean():.3f} (sementes {sm.min():.3f}–{sm.max():.3f})")
r = pd.DataFrame(linhas); print("\n", r.round(3).to_string(index=False))
ag = {v: np.concatenate(e).mean() for v, e in errs.items()}
print("MAE agregado (4 janelas):", {v: round(x, 3) for v, x in ag.items()}, "| redução da correção: %+.2f%%" % (100 * (1 - ag["corrigida"] / ag["bruta"])))
print("por janela:", {j: round(100 * (1 - r[(r.janela == j) & (r.versao == 'corrigida')].mae.iloc[0] / r[(r.janela == j) & (r.versao == 'bruta')].mae.iloc[0]), 2) for j in r.janela.unique()})
