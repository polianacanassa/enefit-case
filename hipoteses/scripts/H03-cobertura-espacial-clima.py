"""H03 — Cobertura espacial do clima. Modelo de PRODUÇÃO, relógio de D-1 11h (clima só da previsão 22–45 h).
Uso: <python com lightgbm> -I H03-cobertura-espacial-clima.py <dir_dados>
Pré-registro (fixado antes de ver resultados):
  janelas: março, abril e maio de 2023 (as 3 de primavera/verão com dados); treino congelado no início de cada janela;
  versões de clima: A (média dos pontos mapeados; condado 12 = média nacional), B (média ponderada por distância inversa dos
  k=4 pontos mais próximos do centróide dos pontos do condado; condado 12 = média nacional), C (A + média nacional dos 112 pontos);
  MAE agregado = MAE sobre todas as linhas de produção das 3 janelas; 3 sementes (média das previsões);
  condado com 3 ou mais pontos mapeados: 0, 2, 3, 4, 5, 7, 9, 10, 11, 14, 15.
Decisões aplicadas: radiação truncada em zero; modelo em nível com capacidade como atributo.
"""
import sys, importlib.util, numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("comum", sys.argv[0].rsplit("/", 1)[0] + "/comum_nivel_b.py")
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
d = sys.argv[1]
mp, todos = C.mapeamento(d)
print("pontos mapeados por condado:", mp.groupby("county").size().to_dict())
fw = C.previsao_d1(d)
res = {}
for nome in ("A", "B"):
    res[nome] = C.clima_condado(fw, mp, todos, C.CLIMA, modo=nome)
cA, nac = res["A"]; cB, _ = res["B"]
nac_cols = {c: f"{c}_nac" for c in C.CLIMA}
cC = cA.merge(nac.rename(columns=nac_cols), on="datetime", how="left")
C.log("clima por condado montado")
tabs = {"A": C.tabela(d, cA, C.CLIMA), "B": C.tabela(d, cB, C.CLIMA), "C": C.tabela(d, cC, C.CLIMA + list(nac_cols.values()))}
feats = {"A": C.FEATS_BASE + C.CLIMA, "B": C.FEATS_BASE + C.CLIMA, "C": C.FEATS_BASE + C.CLIMA + list(nac_cols.values())}
for v in tabs:
    tabs[v] = tabs[v][tabs[v].is_consumption == 0]
C.log("tabelas: " + ", ".join(f"{v}={len(t)}" for v, t in tabs.items()))
JAN = [("2023-03-01", "2023-04-01"), ("2023-04-01", "2023-05-01"), ("2023-05-01", "2023-06-01")]
linhas, pred = [], {v: [] for v in tabs}
testes = []
for a, b in JAN:
    ini, fim = pd.Timestamp(a), pd.Timestamp(b)
    for v, t in tabs.items():
        trn = t[t.datetime < ini - pd.Timedelta(days=1)]
        tst = t[(t.datetime >= ini) & (t.datetime < fim)]
        p, ps = C.ajusta_preve(trn, tst, feats[v])
        e = np.abs(tst.target.values - p)
        pred[v].append(pd.DataFrame({"janela": a[:7], "county": tst.county.values, "err": e, "semente_mae": 0}))
        sm = C.mae_por_semente(tst, ps)
        linhas.append(dict(janela=a[:7], versao=v, n=len(tst), mae=e.mean(), mae_sem_min=sm.min(), mae_sem_max=sm.max()))
        C.log(f"janela {a[:7]} versão {v}: MAE={e.mean():.3f} (sementes {sm.min():.3f}–{sm.max():.3f})")
r = pd.DataFrame(linhas)
pd.set_option("display.width", 200)
print("\n== MAE de produção (kWh por unidade-hora)")
print(r.round(3).to_string(index=False))
allp = {v: pd.concat(pred[v]) for v in pred}
agg = {v: allp[v].err.mean() for v in allp}
print("\nMAE agregado (3 janelas):", {v: round(x, 3) for v, x in agg.items()})
for v in ("B", "C"):
    print(f"  {v} vs A: {100 * (1 - agg[v] / agg['A']):+.2f}%  | por janela:", {j: round(100 * (1 - r[(r.janela == j) & (r.versao == v)].mae.iloc[0] / r[(r.janela == j) & (r.versao == 'A')].mae.iloc[0]), 2) for j in r.janela.unique()})
cont = mp.groupby("county").size()
grandes = set(cont[cont >= 3].index)
print("\n== MAE por condado (agregado das 3 janelas) e variação em relação a A (positivo = melhor)")
tab = pd.DataFrame({v: allp[v].groupby("county").err.mean() for v in allp})
tab["n_pontos"] = tab.index.map(lambda c: int(cont.get(c, 0)))
for v in ("B", "C"):
    tab[f"{v}_vs_A_%"] = 100 * (1 - tab[v] / tab["A"])
print(tab.round(3).to_string())
g = tab[tab.index.isin(grandes)]
print("\ncondados com ≥3 pontos:", sorted(grandes))
for v in ("B", "C"):
    print(f"  {v}: pior variação entre condados com ≥3 pontos = {g[f'{v}_vs_A_%'].min():+.2f}% (condado {int(g[f'{v}_vs_A_%'].idxmin())}); condados que pioram >3%: {[int(c) for c in g.index[g[f'{v}_vs_A_%'] < -3]]}")
