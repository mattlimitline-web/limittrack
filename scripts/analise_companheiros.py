"""Análise de companheiros de equipe numa classificação, para qualquer dupla.

Segue o LIMITLINE Performance Method:

* IDENTIFY / MEASURE: setores por tentativa pareada (pelo horário de início).
* EXPLAIN: fases de cada curva com frenagem (início da frenagem, retomada do
  acelerador, velocidade mínima) e tempo por trecho, em todas as tentativas.
* VALIDATE: quantas tentativas concordam no sinal e quantas passam da
  tolerância; trechos com dado falho marcados.

Convenção: ``ref`` = piloto mais rápido. Diferenças = cmp − ref.
Em segundos e metros, positivo = ``cmp`` mais lento / faz depois.

Uso:
    python scripts/analise_companheiros.py --year 2026 --event "Abu Dhabi" --session Q --ref HAM --cmp LEC

Saída (outputs/tables/<TAG>_*.csv):
    setores_por_tentativa, fases_por_tentativa, trechos_por_tentativa, resumo_sinais, qualidade
"""
from __future__ import annotations

import argparse
import logging

import numpy as np
import pandas as pd

from motorsport_lab import data, laps as L, telemetry as T
from motorsport_lab.config import TABLES_DIR, ensure_output_dirs, setup_cache

TOL_M = 20          # tolerância de posição (m): distância entre amostras + erro de alinhamento
MAX_GAP_S = 0.6     # intervalo sem amostra que marca o trecho como falho


def own_clock_dt(tr, tc, dr, dc, a, b):
    """Tempo de cada piloto entre as posições a e b (escala alinhada): cmp − ref."""
    t = lambda tel, d, x: np.interp(x, d, tel["Seconds"])
    return float((t(tc, dc, b) - t(tc, dc, a)) - (t(tr, dr, b) - t(tr, dr, a)))


def bad_data(tel, d, a, b):
    m = (d >= a) & (d <= b)
    sec = tel["Seconds"].to_numpy()[m]
    imp = bool(tel["Imputed"][m].any()) if "Imputed" in tel else False
    return imp or (len(sec) > 1 and np.diff(sec).max() > MAX_GAP_S)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--event", required=True)
    ap.add_argument("--session", default="Q")
    ap.add_argument("--ref", required=True)
    ap.add_argument("--cmp", required=True)
    a = ap.parse_args()
    logging.disable(logging.WARNING)
    setup_cache()
    ensure_output_dirs()
    tag = f"{a.year}_{a.event.replace(' ', '')}_{a.session}_{a.ref}_{a.cmp}"
    s = data.load_session(a.year, a.event, a.session)
    corners = s.get_circuit_info().corners
    labels = T.corner_labels(corners)
    ref_fast = T.lap_telemetry(s.laps.pick_drivers(a.ref).pick_fastest())
    knots = T._sector_knots(ref_fast)
    lap_len = float(ref_fast["Distance"].max())

    runs = L.paired_push_laps(s, a.ref, a.cmp, pair_by="start")
    runs.to_csv(TABLES_DIR / f"{tag}_setores_por_tentativa.csv", index=False)

    # trechos: de ponto médio a ponto médio entre curvas vizinhas
    cd = corners["Distance"].to_numpy(float)
    mids = np.concatenate(([0.0], (cd[:-1] + cd[1:]) / 2, [lap_len]))
    seg_names = [f"{labels[0]}"] + [f"{x}" for x in labels[1:]]

    phase_rows, seg_rows, qual_rows = [], [], []
    for x in runs.itertuples():
        lr = s.laps.pick_drivers(a.ref); lr = lr[lr.LapNumber == x.LapNumber].iloc[0]
        lc = s.laps.pick_drivers(a.cmp); lc = lc[lc.LapNumber == x.LapNumber_cmp].iloc[0]
        tr, tc = T.lap_telemetry(lr), T.lap_telemetry(lc)
        dr, dc = T.to_reference_distance(tr, ref_fast), T.to_reference_distance(tc, ref_fast)
        run = f"{x.Part} · {a.ref} V{x.LapNumber} × {a.cmp} V{x.LapNumber_cmp}"
        cm = T.compare_corner_phases(T.corner_phases(tr, distance=dr), T.corner_phases(tc, distance=dc), corners)
        cm.insert(0, "run", run)
        phase_rows.append(cm)
        for name, lo, hi in zip(seg_names, mids[:-1], mids[1:]):
            sector = int(np.searchsorted(knots[1:3], (lo + hi) / 2) + 1)
            seg_rows.append({"run": run, "Segment": name, "Sector": sector, "From_m": lo, "To_m": hi,
                             "dt": own_clock_dt(tr, tc, dr, dc, lo, hi),
                             "vmean_diff": float(np.interp(np.arange(lo, hi, 5), dc, tc["Speed"]).mean()
                                                 - np.interp(np.arange(lo, hi, 5), dr, tr["Speed"]).mean()),
                             "bad_data": bad_data(tr, dr, lo, hi) or bad_data(tc, dc, lo, hi)})
        for drv, tel, d in ((a.ref, tr, dr), (a.cmp, tc, dc)):
            f = T.data_quality_flags(tel)
            if len(f):
                f = f.assign(run=run, Driver=drv)
                for col in ("From_m", "To_m"):
                    f[col] = np.interp(f[col], tel["Distance"], d)
                qual_rows.append(f)

    phases = pd.concat(phase_rows, ignore_index=True)
    segs = pd.DataFrame(seg_rows)
    phases.to_csv(TABLES_DIR / f"{tag}_fases_por_tentativa.csv", index=False)
    segs.to_csv(TABLES_DIR / f"{tag}_trechos_por_tentativa.csv", index=False)
    if qual_rows:
        pd.concat(qual_rows, ignore_index=True).to_csv(TABLES_DIR / f"{tag}_qualidade.csv", index=False)

    # resumo: em quantas tentativas cada sinal aparece, e com que sinal
    n = len(runs)
    out = []
    for crn, g in phases.groupby("Corner", sort=False):
        for metric, tol in (("BrakeStart_m_diff", TOL_M), ("Pickup_m_diff", TOL_M), ("FullThrottle_m_diff", TOL_M),
                            ("MinSpeed_diff", 3), ("EntrySpeed_diff", 3)):
            v = g[metric].dropna()
            out.append({"Item": crn, "Metric": metric, "n": len(v), "pos": int((v > 0).sum()), "neg": int((v < 0).sum()),
                        "beyond_tol": int((v.abs() > tol).sum()), "median": v.median(), "min": v.min(), "max": v.max()})
    for name, g in segs.groupby("Segment", sort=False):
        v = g["dt"]
        out.append({"Item": name, "Metric": f"segment_dt_s (S{g.Sector.iloc[0]})", "n": len(v), "pos": int((v > 0).sum()),
                    "neg": int((v < 0).sum()), "beyond_tol": int(g.bad_data.sum()), "median": v.median(),
                    "min": v.min(), "max": v.max()})
    summ = pd.DataFrame(out)
    summ.to_csv(TABLES_DIR / f"{tag}_resumo_sinais.csv", index=False)
    pd.set_option("display.width", 220)
    print(runs[["LapNumber", "LapNumber_cmp", "Part", "dLap", "dSector1", "dSector2", "dSector3"]].round(3).to_string(index=False))
    print("\nFases de curva (cmp − ref; beyond_tol = tentativas além da tolerância):")
    print(summ[~summ.Metric.str.startswith("segment")].round(2).to_string(index=False))
    print("\nTempo por trecho (cmp − ref, s; beyond_tol aqui = tentativas com dado falho no trecho):")
    print(summ[summ.Metric.str.startswith("segment")].round(3).to_string(index=False))
    print(f"\nTrechos: S1 termina em {knots[1]:.0f} m, S2 em {knots[2]:.0f} m, volta {lap_len:.0f} m")


if __name__ == "__main__":
    main()
