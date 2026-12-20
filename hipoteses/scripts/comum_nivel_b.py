"""Código comum dos testes de nível B (carregado por caminho, porque os scripts rodam com `python -I`).

Aplica as decisões de hipoteses/decisoes.md:
  - histórico de clima: rótulo em UTC+3 fixo convertido para a hora local (Europe/Tallinn); linhas da hora duplicada
    do outono são descartadas e as da lacuna da primavera simplesmente não existem (a troca de horário);
  - radiação prevista negativa truncada em zero;
  - modelo em nível, com capacidade (`installed_capacity`, `eic_count`, foto de D-2) como atributo;
  - radiação prevista entra no modelo de consumo.
Relógio dos dados: treino só com alvo até (início da janela − 2 dias); foto de client de D-2; clima de D só da previsão
(`hours_ahead` 22–45, rodada de D-1); lags de 48 h e 168 h. Treino congelado no início de cada janela (sem retreino diário).
"""
import time
import numpy as np
import pandas as pd
import lightgbm as lgb

T0 = time.time()
def log(m):
    print(f"[{time.time()-T0:6.0f}s] {m}", flush=True)

RAD = ["surface_solar_radiation_downwards", "direct_solar_radiation"]
CLIMA = ["temperature", "dewpoint", "cloudcover_total", "cloudcover_low", "cloudcover_mid", "cloudcover_high",
         "10_metre_u_wind_component", "10_metre_v_wind_component", "direct_solar_radiation",
         "surface_solar_radiation_downwards", "snowfall", "total_precipitation"]
JANELAS_2023 = [("2023-02-01", "2023-03-01"), ("2023-03-01", "2023-04-01"), ("2023-04-01", "2023-05-01"), ("2023-05-01", "2023-06-01")]
PARAMS = dict(objective="regression", n_estimators=300, learning_rate=0.1, num_leaves=63, subsample=0.8, subsample_freq=1,
              colsample_bytree=0.8, n_jobs=4, verbose=-1)
SEMENTES = (0, 1, 2)


def mapeamento(d):
    mp = pd.read_csv(f"{d}/weather_station_to_county_mapping.csv")
    mp["la"], mp["lo"] = mp.latitude.round(1), mp.longitude.round(1)
    todos = mp[["la", "lo"]].copy()
    mp = mp.dropna(subset=["county"])[["la", "lo", "county"]].astype({"county": int})
    return mp, todos


def historico_local(d, cols):
    """Histórico observado com a hora local (decisão 1). Devolve (DataFrame com `datetime` local, contagens)."""
    hw = pd.read_csv(f"{d}/historical_weather.csv", parse_dates=["datetime"], usecols=["datetime", "latitude", "longitude"] + cols)
    rot = hw.datetime
    loc = rot.dt.tz_localize("Etc/GMT-3").dt.tz_convert("Europe/Tallinn").dt.tz_localize(None)
    n = len(hw)
    desl = int((loc != rot).sum())
    hw["datetime"] = loc
    dup = hw.duplicated(["latitude", "longitude", "datetime"], keep=False)
    info = dict(linhas=n, deslocadas=desl, pct_deslocadas=round(100 * desl / n, 1), descartadas_hora_duplicada=int(dup.sum()))
    hw = hw[~dup].copy()
    grade = pd.date_range(hw.datetime.min(), hw.datetime.max(), freq="h")
    info["horas_locais_ausentes"] = int(len(grade.difference(pd.DatetimeIndex(hw.datetime.unique()))))
    hw["la"], hw["lo"] = hw.latitude.round(1), hw.longitude.round(1)
    return hw, info


def previsao_d1(d, cols=CLIMA):
    """Previsão (rodada de D-1, hours_ahead 22–45), uma linha por estação e hora-alvo; radiação truncada em zero."""
    fw = pd.read_csv(f"{d}/forecast_weather.csv", parse_dates=["origin_datetime", "forecast_datetime"],
                     usecols=["latitude", "longitude", "origin_datetime", "hours_ahead", "forecast_datetime"] + cols)
    fw = fw[fw.hours_ahead.between(22, 45)].sort_values("origin_datetime").groupby(["latitude", "longitude", "forecast_datetime"]).tail(1)
    for c in RAD:
        if c in fw:
            fw[c] = fw[c].clip(lower=0)
    fw["la"], fw["lo"] = fw.latitude.round(1), fw.longitude.round(1)
    return fw.rename(columns={"forecast_datetime": "datetime"}).drop(columns=["origin_datetime", "hours_ahead"])


def clima_condado(fw, mp, todos, cols, modo="A", k=4):
    """Clima por condado e hora. A: média dos pontos mapeados; B: média ponderada por distância inversa dos k pontos mais
    próximos do centróide dos pontos do condado; condados sem ponto (12) recebem a média nacional."""
    nac = fw.groupby("datetime")[cols].mean()
    if modo == "A":
        r = fw.merge(mp, on=["la", "lo"]).groupby(["county", "datetime"])[cols].mean().reset_index()
    else:
        cen = mp.groupby("county")[["la", "lo"]].mean()
        linhas = []
        for c, (cla, clo) in cen.iterrows():
            dx = (todos.lo - clo) * np.cos(np.radians(cla)); dy = todos.la - cla
            dist = np.hypot(dx, dy)
            sel = todos.assign(dist=dist).nsmallest(k, "dist")
            sel["w"] = 1.0 / np.maximum(sel.dist, 0.05); sel["county"] = c
            linhas.append(sel[["county", "la", "lo", "w"]])
        W = pd.concat(linhas)
        m = fw.merge(W, on=["la", "lo"])
        for c in cols:
            m[c] = m[c] * m.w
        g = m.groupby(["county", "datetime"])
        r = (g[cols].sum().div(g.w.sum(), axis=0)).reset_index()
    faltam = [c for c in range(16) if c not in set(r.county)]
    ext = [nac.reset_index().assign(county=c) for c in faltam]
    return pd.concat([r] + ext, ignore_index=True), nac.reset_index()


def tabela(d, clima_cond, cols, extras=None):
    """Tabela do modelo: alvo + foto de D-2 + lags + clima previsto por condado. Linhas sem foto/alvo/denominador são descartadas."""
    tr = pd.read_csv(f"{d}/train.csv", parse_dates=["datetime"])
    cl = pd.read_csv(f"{d}/client.csv", parse_dates=["date"])
    tr["dia"] = tr.datetime.dt.normalize(); cl["dia"] = cl.date + pd.Timedelta(days=2)
    k = ["county", "is_business", "product_type"]
    df = tr.merge(cl[k + ["dia", "installed_capacity", "eic_count"]], on=k + ["dia"], how="inner")
    df = df[df.target.notna()].copy()
    df["den"] = np.where(df.is_consumption == 0, df.installed_capacity, df.eic_count)
    df = df[df.den > 0]
    base = tr[["prediction_unit_id", "is_consumption", "datetime", "target"]]
    for h in (48, 168):
        l = base.assign(datetime=base.datetime + pd.Timedelta(hours=h)).rename(columns={"target": f"lag{h}"})
        df = df.merge(l, on=["prediction_unit_id", "is_consumption", "datetime"], how="left")
    df = df.merge(clima_cond[["county", "datetime"] + cols], on=["county", "datetime"], how="left")
    df["hour"], df["dow"], df["month"] = df.datetime.dt.hour, df.datetime.dt.day_of_week, df.datetime.dt.month
    df["doy"] = df.datetime.dt.day_of_year
    df["unit"] = df.prediction_unit_id.astype("category")
    return df

FEATS_BASE = ["hour", "dow", "month", "doy", "county", "is_business", "product_type", "is_consumption", "unit",
              "installed_capacity", "eic_count", "lag48", "lag168"]


def ajusta_preve(trn, tst, feats, alvo="target", sementes=SEMENTES):
    """Média das previsões de modelos com sementes diferentes (mesmos hiperparâmetros, sem ajuste)."""
    ps = []
    for s in sementes:
        m = lgb.LGBMRegressor(**PARAMS, random_state=s).fit(trn[feats], trn[alvo])
        ps.append(m.predict(tst[feats]))
    return np.mean(ps, axis=0), ps


def mae_por_semente(tst, ps, alvo="target"):
    return np.array([np.abs(tst[alvo].values - p).mean() for p in ps])
