"""H08 — Custo de desbalanço proxy (|erro| × preço) contra MAE, na escolha entre modelos candidatos.
Uso: <python com lightgbm> -I H08-custo-desbalanco-ponderado.py <dir_dados>
Candidatos (definidos antes de ver resultados), nas janelas fev–mai/2023 com treino congelado no início de cada janela e relógio de D-1 11h:
  A = modelo único (is_consumption como atributo); B = dois modelos (consumo e produção); N = linha de base: valor de 168 h antes (lag168).
Preço: `euros_per_mwh` da hora do dia D (avaliação posterior; não é atributo), alinhado à hora local somando 1 h ao forecast_date (decisão H27).
Custo proxy (€) = |erro em kWh| / 1000 × preço (€/MWh). Duas versões: por unidade (soma de |erro_i| × preço) e da carteira (|soma dos erros| por hora × preço),
a da carteira com erro de consumo menos erro de produção (posição líquida), como a empresa liquida o desbalanço.
Preço de desbalanço da Elering: não consultado (sem acesso); só o proxy do preço do dia seguinte.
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
pr = pd.read_csv(f"{d}/electricity_prices.csv", parse_dates=["forecast_date"]).drop_duplicates("forecast_date")
pr["datetime"] = pr.forecast_date + pd.Timedelta(hours=1)
preco = pr.set_index("datetime").euros_per_mwh
C.log(f"tabela: {len(t)} linhas")

# ---------- (1) estrutura do preço (não depende de modelo)
def estrutura(s, nome):
    lim = s.quantile(0.9)
    top = s[s >= lim]
    print(f"{nome}: n={len(s)} mediana={s.median():.1f} média={s.mean():.1f} p90={lim:.1f} | média dos 10% mais caros={top.mean():.1f} → razão à mediana = {top.mean() / s.median():.2f}")
print("== Estrutura do preço")
estrutura(preco, "série inteira (set/2021–mai/2023)")
jan = preco[(preco.index >= "2023-02-01") & (preco.index < "2023-06-01")]
estrutura(jan, "fev–mai/2023 (janelas de teste)")
estrutura(preco[(preco.index >= "2022-08-01") & (preco.index < "2022-12-01")], "ago–nov/2022 (crise)")

# ---------- (2) previsões dos candidatos
linhas = []
for a, b in C.JANELAS_2023:
    ini, fim = pd.Timestamp(a), pd.Timestamp(b)
    trn = t[t.datetime < ini - pd.Timedelta(days=1)]; ts = t[(t.datetime >= ini) & (t.datetime < fim)].copy()
    ts["pA"], _ = C.ajusta_preve(trn, ts, feats)
    pb = np.zeros(len(ts))
    for ic in (0, 1):
        mt, ms = trn.is_consumption == ic, (ts.is_consumption == ic).values
        pb[ms], _ = C.ajusta_preve(trn[mt], ts[ms], featsB)
    ts["pB"] = pb
    ts["pN"] = ts.lag168
    linhas.append(ts); C.log(f"{a[:7]} previsto")
ts = pd.concat(linhas)
ts = ts[ts.pN.notna()].copy()   # mesma amostra para os 3 candidatos (lag168 disponível)
ts["preco"] = ts.datetime.map(preco)
ts = ts[ts.preco.notna()]
print(f"\nlinhas avaliadas (mesma amostra para os três): {len(ts)} | horas distintas: {ts.datetime.nunique()}")

mods = {"A (único)": "pA", "B (separados)": "pB", "N (lag 168 h)": "pN"}
res = {}
for nome, c in mods.items():
    e = (ts[c] - ts.target)                       # erro com sinal (kWh)
    ea = e.abs()
    custo_u = (ea / 1000 * ts.preco).sum()
    # carteira: posição líquida = consumo − produção; erro líquido por hora
    sgn = np.where(ts.is_consumption == 1, 1.0, -1.0)
    liq = (e * sgn).groupby(ts.datetime).sum()
    pr_h = ts.groupby("datetime").preco.first()
    custo_c = (liq.abs() / 1000 * pr_h).sum()
    # fração do custo nos 10% de horas mais caras (por preço, entre as horas avaliadas)
    lim = pr_h.quantile(0.9); caras = pr_h >= lim
    fr_c = (liq.abs() / 1000 * pr_h)[caras].sum() / custo_c
    fr_u = ((ea / 1000 * ts.preco)[ts.datetime.map(caras).astype(bool)]).sum() / custo_u
    res[nome] = dict(MAE=ea.mean(), custo_unidade_eur=custo_u, custo_carteira_eur=custo_c, MAE_carteira_kWh=liq.abs().mean(),
                     frac_custo_top10_unidade=fr_u, frac_custo_top10_carteira=fr_c)
r = pd.DataFrame(res).T
pd.set_option("display.width", 250); pd.set_option("display.float_format", lambda x: f"{x:,.3f}")
print("\n== Candidatos (fev–mai/2023)")
print(r.to_string())
print("\nordem por MAE (melhor primeiro):                   ", list(r.MAE.sort_values().index))
print("ordem por custo proxy por unidade:                 ", list(r.custo_unidade_eur.sort_values().index))
print("ordem por custo proxy da carteira:                 ", list(r.custo_carteira_eur.sort_values().index))
print("ordem por MAE da carteira (erro líquido, kWh/h):   ", list(r.MAE_carteira_kWh.sort_values().index))

# fração do custo nos 10% de horas mais caras: referência se o custo fosse proporcional ao nº de horas (10%)
lim = ts.groupby("datetime").preco.first().quantile(0.9)
print(f"\nlimite do top 10% de preço nas horas avaliadas: {lim:.1f} €/MWh")
# por janela (estabilidade da ordem)
print("\n== Ordem por janela (MAE | custo da carteira)")
for (a, b) in C.JANELAS_2023:
    x = ts[(ts.datetime >= a) & (ts.datetime < b)]
    om, oc = {}, {}
    for nome, c in mods.items():
        e = x[c] - x.target
        om[nome] = e.abs().mean()
        sg = np.where(x.is_consumption == 1, 1.0, -1.0)
        liq = (e * sg).groupby(x.datetime).sum().abs()
        oc[nome] = (liq / 1000 * x.groupby("datetime").preco.first()).sum()
    print(a[:7], "MAE:", list(pd.Series(om).sort_values().index), "| custo carteira:", list(pd.Series(oc).sort_values().index))
