"""Projeto 01 · teste da hipótese "acerto mais agressivo de Verstappen".

O que um acerto mais instável na traseira (carro "solto") tenderia a deixar
na telemetria pública, se fosse a causa:
  1. retomada do acelerador mais tardia e mais gradual na saída das curvas lentas;
  2. mais "hesitação": o acelerador volta a cair depois de ter subido (correções);
  3. velocidade menor alguns metros depois da saída (tração).
Um acerto de menos asa (menos arrasto) deixaria outra marca: mais velocidade
máxima nas retas e menos velocidade nas curvas rápidas.

Este script mede essas marcas nas 5 tentativas pareadas. Medir as marcas não
prova a causa: traçado, energia e pilotagem deixam marcas parecidas.

Saída: outputs/tables/2026_AbuDhabi_Q_HAD_VER_teste_acerto.csv
"""
import logging
import numpy as np, pandas as pd
logging.disable(logging.WARNING)
from motorsport_lab import data, telemetry as T, laps as L
from motorsport_lab.config import setup_cache, TABLES_DIR

setup_cache()
s = data.load_session(2026, "Abu Dhabi", "Q")
ref_fast = T.lap_telemetry(s.laps.pick_drivers("HAD").pick_fastest())
corners = s.get_circuit_info().corners
cd = dict(zip(T.corner_labels(corners), corners["Distance"]))
EXITS = {"T5": cd["T5"], "T6": cd["T6"], "T9": cd["T9"], "T14": cd["T14"], "T16": cd["T16"]}
STRAIGHTS = {"reta_T5_T6": (1800, 2400), "reta_T8_T9": (3000, 3450)}

def exit_metrics(tel, d, c):
    m = (d > c - 60) & (d < c + 250)
    dd, thr, v = d[m], tel["Throttle"].to_numpy()[m], tel["Speed"].to_numpy()[m]
    i0 = np.argmin(np.where(dd < c + 80, v, np.inf))              # ponto de mínima
    after = slice(i0, None)
    up = np.where(thr[after] >= 10)[0]
    full = np.where(thr[after] >= 98)[0]
    pick = dd[after][up[0]] if len(up) else np.nan
    full_m = dd[after][full[0]] if len(full) else np.nan
    seg = thr[after][: (full[0] + 1) if len(full) else None]
    drops = int(np.sum(np.diff(seg) < -10))                       # acelerador recua > 10 pontos
    v100 = np.interp(dd[after][0] + 100, dd, v)                   # velocidade 100 m após a mínima
    return pick, full_m - pick, drops, v100

runs = L.paired_push_laps(s, "HAD", "VER")
rows = []
for n, part in zip(runs.LapNumber, runs.Part):
    lr = s.laps.pick_drivers("HAD"); lr = lr[lr.LapNumber == n].iloc[0]
    lc = s.laps.pick_drivers("VER"); lc = lc[lc.LapNumber == n].iloc[0]
    tr, tc = T.lap_telemetry(lr), T.lap_telemetry(lc)
    dr, dc = T.to_reference_distance(tr, ref_fast), T.to_reference_distance(tc, ref_fast)
    row = {"run": f"{part} V{n}"}
    for k, c in EXITS.items():
        a, b = exit_metrics(tr, dr, c), exit_metrics(tc, dc, c)
        row[f"{k}_ramp_diff_m"] = b[1] - a[1]          # + = VER leva mais metros de 10% a 100%
        row[f"{k}_drops_HAD"], row[f"{k}_drops_VER"] = a[2], b[2]
        row[f"{k}_v100_diff"] = b[3] - a[3]            # + = VER mais rápido 100 m após a mínima
    for k, (a0, b0) in STRAIGHTS.items():
        row[f"{k}_vmax_diff"] = tc["Speed"][(dc > a0) & (dc < b0)].max() - tr["Speed"][(dr > a0) & (dr < b0)].max()
    rows.append(row)
df = pd.DataFrame(rows)
df.to_csv(TABLES_DIR / "2026_AbuDhabi_Q_HAD_VER_teste_acerto.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 50)
print(df.round(1).T.to_string())
