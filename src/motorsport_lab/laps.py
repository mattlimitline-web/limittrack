"""Análises a partir dos tempos de volta: setores, consistência e qualificação × corrida.

Filtragem das voltas
--------------------
Uma volta com Safety Car, de entrada ou saída dos boxes, ou com tempo
anulado distorce as médias. A função :func:`clean_laps` documenta os filtros
usados para que qualquer resultado possa ser reproduzido:

* ``pick_wo_box()``: tira as voltas de entrada e saída dos boxes;
* ``pick_track_status("1")``: só voltas com pista totalmente livre (bandeira verde);
* ``pick_quicklaps(threshold)``: só voltas até ``threshold`` × a volta mais rápida
  (padrão do FastF1: 107 %);
* remove voltas com ``Deleted == True`` (limite de pista), quando a coluna existe.
"""

from __future__ import annotations

import pandas as pd

SECTORS = ["Sector1Time", "Sector2Time", "Sector3Time"]


def _seconds(s: pd.Series) -> pd.Series:
    return s.dt.total_seconds()


def clean_laps(laps, threshold: float = 1.07):
    """Aplica os filtros descritos no módulo e retorna um ``fastf1.core.Laps``."""
    out = laps.pick_wo_box().pick_track_status("1").pick_quicklaps(threshold)
    if "Deleted" in out.columns:
        out = out[out["Deleted"].fillna(False) == False]  # noqa: E712
    return out


# ---------------------------------------------------------------------------
# Setores
# ---------------------------------------------------------------------------

def sector_comparison(laps, drivers: list[str]) -> pd.DataFrame:
    """Compara os setores da volta mais rápida de cada piloto.

    Também calcula a "volta ideal" (soma dos melhores setores de cada piloto
    na sessão), que mostra quanto tempo ficou na mesa. Ela não é uma volta
    que realmente aconteceu.
    """
    rows = []
    for drv in drivers:
        d = laps.pick_drivers(drv)
        fastest = d.pick_fastest()
        if fastest is None:
            continue
        row = {"Driver": drv, "LapTime": fastest["LapTime"].total_seconds()}
        for i, s in enumerate(SECTORS, 1):
            row[f"S{i}"] = fastest[s].total_seconds()
            row[f"BestS{i}"] = _seconds(d[s]).min()
        row["IdealLap"] = sum(row[f"BestS{i}"] for i in (1, 2, 3))
        row["IdealGap"] = row["LapTime"] - row["IdealLap"]
        rows.append(row)
    df = pd.DataFrame(rows).set_index("Driver")
    for i in (1, 2, 3):
        df[f"S{i}_gap"] = df[f"S{i}"] - df[f"S{i}"].min()
    return df


# ---------------------------------------------------------------------------
# Consistência
# ---------------------------------------------------------------------------

def consistency(laps, drivers: list[str] | None = None, threshold: float = 1.07) -> pd.DataFrame:
    """Métricas de consistência sobre as voltas limpas de cada piloto.

    * ``StdDev``: desvio padrão (s). É sensível a voltas atípicas.
    * ``IQR``: intervalo interquartil (s). É mais robusto a voltas atípicas.
    * ``CV_pct``: coeficiente de variação (desvio / média × 100).

    Atenção: em corrida, desgaste de pneu, consumo de combustível e tráfego
    também mudam o tempo de volta. Uma variação maior **não** quer dizer, por
    si só, que o piloto é menos consistente. Compare stints com o mesmo
    composto e interprete com cuidado.
    """
    cl = clean_laps(laps, threshold)
    drivers = drivers or sorted(cl["Driver"].dropna().unique())
    rows = []
    for drv in drivers:
        t = _seconds(cl.pick_drivers(drv)["LapTime"]).dropna()
        if len(t) < 3:
            continue
        rows.append({"Driver": drv, "Laps": len(t), "Mean": t.mean(), "Median": t.median(),
                     "StdDev": t.std(), "IQR": t.quantile(.75) - t.quantile(.25),
                     "CV_pct": t.std() / t.mean() * 100})
    return pd.DataFrame(rows).set_index("Driver").sort_values("IQR")


def stint_summary(laps, driver: str, threshold: float = 1.07) -> pd.DataFrame:
    """Resumo por stint (composto, número de voltas, média, mediana e tendência).

    ``Trend_s_per_lap`` é a inclinação de uma reta (mínimos quadrados) do
    tempo de volta em função da idade do pneu. É uma medida **observada** da
    evolução do ritmo. Dizer que ela vem de degradação do pneu, de combustível
    ou de gestão é uma **hipótese**.
    """
    cl = clean_laps(laps, threshold).pick_drivers(driver)
    rows = []
    for stint, g in cl.groupby("Stint"):
        t = _seconds(g["LapTime"])
        x = g["TyreLife"].astype(float)
        mask = t.notna() & x.notna()
        trend = (pd.Series(t[mask]).cov(x[mask]) / x[mask].var()) if mask.sum() >= 3 else float("nan")
        rows.append({"Stint": int(stint), "Compound": g["Compound"].iloc[0], "Laps": int(mask.sum()),
                     "Mean": t.mean(), "Median": t.median(), "Trend_s_per_lap": trend})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Classificação × corrida
# ---------------------------------------------------------------------------

def quali_vs_race(quali_laps, race_laps, drivers: list[str], threshold: float = 1.07) -> pd.DataFrame:
    """Compara a melhor volta na classificação com o ritmo de corrida.

    ``RacePaceMedian`` é a mediana das voltas limpas de corrida.
    ``PaceDrop_s`` = ritmo de corrida − melhor volta da classificação.

    A diferença é **esperada**, porque na corrida o carro sai com combustível
    alto e o pneu se desgasta. O valor útil é a comparação **entre pilotos**:
    quem perde menos entre a classificação e a corrida.
    """
    clean_race = clean_laps(race_laps, threshold)
    rows = []
    for drv in drivers:
        q = quali_laps.pick_drivers(drv).pick_fastest()
        r = _seconds(clean_race.pick_drivers(drv)["LapTime"]).dropna()
        if q is None or r.empty:
            continue
        qt = q["LapTime"].total_seconds()
        rows.append({"Driver": drv, "QualiBest": qt, "RacePaceMedian": r.median(),
                     "RaceBest": r.min(), "RaceCleanLaps": len(r), "PaceDrop_s": r.median() - qt})
    return pd.DataFrame(rows).set_index("Driver").sort_values("PaceDrop_s")


# ---------------------------------------------------------------------------
# Comparação volta a volta (classificação)
# ---------------------------------------------------------------------------

def paired_push_laps(session, ref: str, cmp: str, pair_by: str = "lap",
                     max_start_gap_s: float = 30.0) -> pd.DataFrame:
    """Pareia as voltas lançadas de dois pilotos da mesma tentativa (run).

    ``pair_by``:

    * ``"lap"``: pelo número da volta. Funciona quando os dois saíram juntos
      em todas as tentativas e têm a mesma contagem de voltas.
    * ``"start"``: pelo horário de início da volta (``LapStartTime``), com
      tolerância de ``max_start_gap_s``. Use quando um piloto fez uma saída a
      mais e a contagem de voltas ficou diferente.

    Só entram voltas válidas (com tempo e sem entrada no box) feitas pelos dois.
    Retorna a parte da classificação (Q1, Q2, Q3), os tempos e as diferenças
    ``d*`` = cmp − ref (positivo = ``cmp`` mais lento). Com ``"start"``, a
    coluna ``LapNumber`` é a volta de ``ref`` e ``LapNumber_cmp`` a de ``cmp``.
    """
    if pair_by == "start":
        return _paired_by_start(session, ref, cmp, max_start_gap_s)
    parts = {}
    try:
        for name, q in zip(("Q1", "Q2", "Q3"), session.laps.split_qualifying_sessions()):
            if q is not None:
                for n in q.pick_drivers(ref)["LapNumber"]:
                    parts[n] = name
    except Exception:
        pass
    def valid(drv):
        laps = session.laps.pick_drivers(drv).pick_wo_box()
        if "Deleted" in laps.columns:   # pode vir vazia (None); pick_not_deleted falha nesse caso
            laps = laps[laps["Deleted"].fillna(False).astype(bool) == False]  # noqa: E712
        return laps
    a, b = valid(ref), valid(cmp)
    cols = ["LapNumber", "LapTime"] + SECTORS
    m = pd.merge(a[cols], b[cols], on="LapNumber", suffixes=("_ref", "_cmp")).dropna()
    best = min(m["LapTime_ref"].min(), m["LapTime_cmp"].min())
    m = m[(m["LapTime_ref"] <= best * 1.07) & (m["LapTime_cmp"] <= best * 1.07)]   # só voltas lançadas
    out = pd.DataFrame({"LapNumber": m["LapNumber"].astype(int),
                        "Part": m["LapNumber"].map(parts)})
    for c in ["LapTime"] + SECTORS:
        out[f"{c}_ref"] = _seconds(m[f"{c}_ref"])
        out[f"{c}_cmp"] = _seconds(m[f"{c}_cmp"])
        out[f"d{c.replace('Time', '')}"] = out[f"{c}_cmp"] - out[f"{c}_ref"]
    return out.reset_index(drop=True)


def _qualifying_parts(session, driver: str) -> dict:
    parts = {}
    try:
        for name, q in zip(("Q1", "Q2", "Q3"), session.laps.split_qualifying_sessions()):
            if q is not None:
                for n in q.pick_drivers(driver)["LapNumber"]:
                    parts[n] = name
    except Exception:
        pass
    return parts


def _valid_laps(session, drv):
    laps = session.laps.pick_drivers(drv).pick_wo_box()
    if "Deleted" in laps.columns:
        laps = laps[laps["Deleted"].fillna(False).astype(bool) == False]  # noqa: E712
    return laps


def _paired_by_start(session, ref, cmp, max_gap_s):
    cols = ["LapNumber", "LapStartTime", "LapTime"] + SECTORS
    a = _valid_laps(session, ref)[cols].dropna().sort_values("LapStartTime")
    b = _valid_laps(session, cmp)[cols].dropna().sort_values("LapStartTime")
    m = pd.merge_asof(pd.DataFrame(a), pd.DataFrame(b), on="LapStartTime", suffixes=("_ref", "_cmp"),
                      direction="nearest", tolerance=pd.Timedelta(seconds=max_gap_s)).dropna()
    best = min(m["LapTime_ref"].min(), m["LapTime_cmp"].min())
    m = m[(m["LapTime_ref"] <= best * 1.07) & (m["LapTime_cmp"] <= best * 1.07)]
    parts = _qualifying_parts(session, ref)
    out = pd.DataFrame({"LapNumber": m["LapNumber_ref"].astype(int),
                        "LapNumber_cmp": m["LapNumber_cmp"].astype(int),
                        "Part": m["LapNumber_ref"].map(parts)})
    for c in ["LapTime"] + SECTORS:
        out[f"{c}_ref"] = _seconds(m[f"{c}_ref"])
        out[f"{c}_cmp"] = _seconds(m[f"{c}_cmp"])
        out[f"d{c.replace('Time', '')}"] = out[f"{c}_cmp"] - out[f"{c}_ref"]
    return out.reset_index(drop=True)
