"""H22 — Modelo único (A) contra dois modelos, um por alvo (B). Relógio de D-1 11h.
Uso: <python com lightgbm> -I H22-modelos-separados.py <dir_dados>
Pré-registro: janelas fev, mar, abr e mai de 2023; treino congelado no início da janela; mesmas linhas, mesmos atributos, mesmos hiperparâmetros
(sem ajuste) por modelo, 3 sementes (média das previsões); A = 1 modelo com `is_consumption` como atributo; B = 1 modelo de produção + 1 de consumo.
Decisões aplicadas: radiação truncada em zero (e prevista entra no consumo); modelo em nível com capacidade como atributo.
"""
import sys, importlib.util, numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("comum", sys.argv[0].rsplit("/", 1)[0] + "/comum_nivel_b.py")
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
d = sys.argv[1]
mp, todos = C.mapeamento(d)
fw = C.previsao_d1(d)
cA, _ = C.clima_condado(fw, mp, todos, C.CLIMA, "A")
t = C.tabela(d, cA, C.CLIMA)
feats = C.FEATS_BASE + C.CLIMA
featsB = [f for f in feats if f != "is_consumption"]
C.log(f"tabela: {len(t)} linhas")
rows = []
for a, b in C.JANELAS_2023:
    ini, fim = pd.Timestamp(a), pd.Timestamp(b)
    trn = t[t.datetime < ini - pd.Timedelta(days=1)]; ts = t[(t.datetime >= ini) & (t.datetime < fim)]
    pa, psa = C.ajusta_preve(trn, ts, feats)
    pb = np.zeros(len(ts)); psb = [np.zeros(len(ts)) for _ in C.SEMENTES]
    for ic in (0, 1):
        mt, ms = trn.is_consumption == ic, (ts.is_consumption == ic).values
        p, ps = C.ajusta_preve(trn[mt], ts[ms], featsB)
        pb[ms] = p
        for i in range(len(C.SEMENTES)):
            psb[i][ms] = ps[i]
    y = ts.target.values
    cons = (ts.is_consumption == 1).values
    ea, eb = np.abs(y - pa), np.abs(y - pb)
    rows.append(dict(janela=a[:7], n=len(ts), tot_A=ea.mean(), tot_B=eb.mean(), cons_A=ea[cons].mean(), cons_B=eb[cons].mean(),
                     prod_A=ea[~cons].mean(), prod_B=eb[~cons].mean(),
                     tot_A_sem=(C.mae_por_semente(ts, psa).min(), C.mae_por_semente(ts, psa).max()),
                     tot_B_sem=(C.mae_por_semente(ts, psb).min(), C.mae_por_semente(ts, psb).max())))
    C.log(f"{a[:7]}: total A={ea.mean():.3f} B={eb.mean():.3f}")
r = pd.DataFrame(rows)
for g in ("tot", "cons", "prod"):
    r[f"{g}_ganho_pct"] = 100 * (1 - r[f"{g}_B"] / r[f"{g}_A"])
pd.set_option("display.width", 250)
print("\n== MAE por janela (kWh por unidade-hora) e ganho de B sobre A (positivo = B melhor)")
print(r.drop(columns=["tot_A_sem", "tot_B_sem"]).round(3).to_string(index=False))
print("faixa do MAE total entre sementes (A / B):", [(f"{x[0]:.2f}–{x[1]:.2f}", f"{y[0]:.2f}–{y[1]:.2f}") for x, y in zip(r.tot_A_sem, r.tot_B_sem)])
print(f"\nganho médio do MAE total: {r.tot_ganho_pct.mean():+.2f}% | janelas com ganho ≥3%: {(r.tot_ganho_pct >= 3).sum()} de {len(r)} | janelas em que B piora o total: {(r.tot_ganho_pct < 0).sum()}")
print(f"ganho no consumo por janela: {r.cons_ganho_pct.round(2).tolist()} | pior piora do consumo: {r.cons_ganho_pct.min():+.2f}% (limite −1%)")
print(f"ganho na produção por janela: {r.prod_ganho_pct.round(2).tolist()}")
