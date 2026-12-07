"""Projeto 01 · VALIDATE: quanto tempo cada trecho do S3 custa, tentativa por tentativa.

Para cada tentativa pareada (e para as voltas mais rápidas), mede a diferença
de tempo (VER − HAD) em trechos do S3 pelo relógio de cada piloto entre duas
posições da escala alinhada. A soma de todos os trechos do S3 bate exatamente
com o tempo oficial do setor (as âncoras garantem isso).

Limite: o alinhamento entre as voltas tem erro de ~10 m. Em alta velocidade,
10 m valem ~0,15 s, mais que os efeitos medidos nos trechos. Por isso o sinal
de cada trecho só vale se for consistente entre tentativas, e mesmo assim é
indício, não prova. ``*_falho`` = há amostra imputada ou intervalo > 0,6 s.

Saída: outputs/tables/2026_AbuDhabi_Q_HAD_VER_custo_por_trecho.csv
Uso:   python scripts/projeto01_custo_trechos.py
"""
import numpy as np, pandas as pd, logging
logging.disable(logging.WARNING)
from motorsport_lab import data, telemetry as T, laps as L
from motorsport_lab.config import setup_cache
setup_cache()
s = data.load_session(2026, "Abu Dhabi", "Q")
ref_fast = T.lap_telemetry(s.laps.pick_drivers("HAD").pick_fastest())
SEG = {"T9_saida": (3650, 3850), "T10_T11": (3850, 4200), "T14_T15": (4700, 4960), "T16_frenagem": (4960, 5100),
       "S3_inteiro": (None, None)}
def seg_dt(tr, tc, dr, dc, a, b, grid_step=1.0):
    """Tempo de cada piloto no trecho = diferença do relógio dele entre as posições a e b
    (na escala alinhada). Soma exatamente o tempo oficial entre âncoras."""
    t = lambda tel, d, x: np.interp(x, d, tel["Seconds"])
    return float((t(tc, dc, b) - t(tc, dc, a)) - (t(tr, dr, b) - t(tr, dr, a)))
def imputed_or_gap(tc, dc, a, b):
    m = (dc >= a) & (dc <= b)
    imp = bool(tc["Imputed"][m].any()); sec = tc["Seconds"].to_numpy()[m]
    return imp or (len(sec) > 1 and np.diff(sec).max() > 0.6)
runs = L.paired_push_laps(s, "HAD", "VER")
pairs = [("rápida", s.laps.pick_drivers("HAD").pick_fastest(), s.laps.pick_drivers("VER").pick_fastest())]
for n, part in zip(runs.LapNumber, runs.Part):
    r = s.laps.pick_drivers("HAD"); c = s.laps.pick_drivers("VER")
    pairs.append((f"{part} V{n}", r[r.LapNumber == n].iloc[0], c[c.LapNumber == n].iloc[0]))
rows = []
for name, lr, lc in pairs:
    tr, tc = T.lap_telemetry(lr), T.lap_telemetry(lc)
    dr, dc = T.to_reference_distance(tr, ref_fast), T.to_reference_distance(tc, ref_fast)
    s2 = T._sector_knots(ref_fast)[2]
    row = {"run": name, "dS3_oficial": lc["Sector3Time"].total_seconds() - lr["Sector3Time"].total_seconds()}
    for k, (a, b) in SEG.items():
        if k == "S3_inteiro": a, b = s2, ref_fast["Distance"].max()
        row[k] = seg_dt(tr, tc, dr, dc, a, b)
        row[k + "_falho"] = imputed_or_gap(tc, dc, a, b) or imputed_or_gap(tr, dr, a, b)
    rows.append(row)
df = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(df.round(3).to_string())
df.to_csv("outputs/tables/2026_AbuDhabi_Q_HAD_VER_custo_por_trecho.csv", index=False)
