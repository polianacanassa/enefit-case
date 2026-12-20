"""H11 — Feriados estonianos e atributo de feriado no modelo de CONSUMO. Relógio de D-1 11h.
Uso: <python com lightgbm e holidays> -I H11-feriados-estonia.py <dir_dados>
Calendário: `holidays.country_holidays("EE")` (decisão do portão); lista e versão impressas abaixo.
Pré-registro:
  A = modelo base (hora, dia da semana, mês, dia do ano, unidade, capacidade, lags de 48 h e 168 h, clima previsto com radiação);
  B = A + `feriado` (o dia é feriado nacional) + `vespera` (o dia seguinte é feriado), ambos da biblioteca;
  feriados avaliados: os de 2021-12-01 a 2023-05-31 (mín. 90 dias de treino); cada feriado é previsto com um treino só até D-2
  (retreino por feriado, A e B); MAE nos dias de feriado = MAE de consumo sobre todas as linhas de consumo desses dias, agrupadas;
  MAE total: janelas mensais de 2021-12 a 2023-05, treino congelado no início de cada janela (todos os dias, feriados inclusive);
  2 sementes (média das previsões), mesmos hiperparâmetros do módulo comum.
"""
import sys, importlib.util, numpy as np, pandas as pd, holidays
spec = importlib.util.spec_from_file_location("comum", sys.argv[0].rsplit("/", 1)[0] + "/comum_nivel_b.py")
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
d = sys.argv[1]
SEM = (0, 1)
cal = holidays.country_holidays("EE", years=[2021, 2022, 2023], language="en_US")
fer = pd.Series({pd.Timestamp(k): v for k, v in sorted(cal.items())})
print("biblioteca holidays", holidays.__version__, "| feriados de EE 2021–2023 gerados:")
print(fer.to_string())
FER = set(fer.index)
mp, todos = C.mapeamento(d)
fw = C.previsao_d1(d)
cA, _ = C.clima_condado(fw, mp, todos, C.CLIMA, "A")
df = C.tabela(d, cA, C.CLIMA)
df = df[df.is_consumption == 1].copy()
df["dia"] = df.datetime.dt.normalize()
df["feriado"] = df.dia.isin(FER).astype(int)
df["vespera"] = (df.dia + pd.Timedelta(days=1)).isin(FER).astype(int)
FA = C.FEATS_BASE + C.CLIMA
FB = FA + ["feriado", "vespera"]
C.log(f"tabela de consumo: {len(df)} linhas; linhas em feriado: {int(df.feriado.sum())}; em véspera: {int(df.vespera.sum())}")

def prevê(trn, tst, feats):
    p = np.mean([C.lgb.LGBMRegressor(**C.PARAMS, random_state=s).fit(trn[feats], trn.target).predict(tst[feats]) for s in SEM], axis=0)
    return p

# ---- feriados: um treino por feriado (até D-2) ----
datas = [h for h in sorted(FER) if pd.Timestamp("2021-12-01") <= h <= pd.Timestamp("2023-05-31")]
linhas, eA, eB = [], [], []
for h in datas:
    trn = df[df.datetime < h - pd.Timedelta(days=1)]
    tst = df[df.dia == h]
    if len(tst) == 0 or (h - df.datetime.min().normalize()).days < 90:
        continue
    pa, pb = prevê(trn, tst, FA), prevê(trn, tst, FB)
    ea, eb = np.abs(tst.target.values - pa), np.abs(tst.target.values - pb)
    eA.append(ea); eB.append(eb)
    linhas.append(dict(feriado=h.date(), nome=fer[h], n=len(tst), mae_A=ea.mean(), mae_B=eb.mean(), ganho_pct=100 * (1 - eb.mean() / ea.mean()),
                       feriados_no_treino=int(trn.dia.drop_duplicates().isin(FER).sum())))
    C.log(f"{h.date()} {fer[h][:28]:28s} A={ea.mean():.2f} B={eb.mean():.2f}")
r = pd.DataFrame(linhas)
pd.set_option("display.width", 220)
print("\n== MAE de consumo por feriado (treino só até D-2)")
print(r.round(2).to_string(index=False))
mA, mB = np.concatenate(eA).mean(), np.concatenate(eB).mean()
print(f"\nMAE nos {len(r)} feriados (linhas agrupadas): A={mA:.3f}, B={mB:.3f}, redução={100*(1-mB/mA):+.2f}%")
print("feriados com B melhor:", int((r.ganho_pct > 0).sum()), "de", len(r), "| mediana do ganho:", round(r.ganho_pct.median(), 2), "%")
seg = r[r.feriados_no_treino > 0]
print(f"só feriados com ao menos um feriado no treino (n={len(seg)}): redução do MAE agrupado = {100*(1 - np.concatenate([eB[i] for i in seg.index]).mean()/np.concatenate([eA[i] for i in seg.index]).mean()):+.2f}%")
seg0 = r[r.feriados_no_treino == 0]
if len(seg0):
    print(f"feriados sem nenhum feriado no treino (n={len(seg0)}): redução = {100*(1 - np.concatenate([eB[i] for i in seg0.index]).mean()/np.concatenate([eA[i] for i in seg0.index]).mean()):+.2f}%")

# ---- MAE total: janelas mensais ----
meses = pd.period_range("2021-12", "2023-05", freq="M")
tot = []
tA = tB = 0.0; nT = 0; hA = hB = 0.0; nH = 0
for m in meses:
    ini, fim = m.start_time, (m + 1).start_time
    trn = df[df.datetime < ini - pd.Timedelta(days=1)]; tst = df[(df.datetime >= ini) & (df.datetime < fim)]
    pa, pb = prevê(trn, tst, FA), prevê(trn, tst, FB)
    ea, eb = np.abs(tst.target.values - pa), np.abs(tst.target.values - pb)
    tA += ea.sum(); tB += eb.sum(); nT += len(tst)
    fe = tst.feriado.values == 1
    hA += ea[fe].sum(); hB += eb[fe].sum(); nH += int(fe.sum())
    tot.append(dict(mes=str(m), n=len(tst), mae_A=ea.mean(), mae_B=eb.mean(), ganho_pct=100 * (1 - eb.mean() / ea.mean())))
    C.log(f"{m}: A={ea.mean():.3f} B={eb.mean():.3f}")
t = pd.DataFrame(tot)
print("\n== MAE total de consumo por mês (treino congelado no início do mês)")
print(t.round(3).to_string(index=False))
print(f"\nMAE total (todos os dias, {len(meses)} meses): A={tA/nT:.3f}, B={tB/nT:.3f}, variação de B vs A = {100*(1-(tB/nT)/(tA/nT)):+.2f}% (positivo = B melhor; o limite de piora é −0,5%)")
print(f"MAE nos dias de feriado dentro dessas janelas (treino congelado): A={hA/nH:.3f}, B={hB/nH:.3f}, redução={100*(1-(hB/nH)/(hA/nH)):+.2f}% (n={nH})")
