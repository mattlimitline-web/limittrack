"""Relatório técnico do Projeto 01 (página HTML) no estilo LIMITLINE.

Tabelas e números vêm de ``outputs/tables`` e ``outputs/figures/projeto01``
(rode ``scripts/projeto01_figuras.py`` antes). O texto interpretativo segue as
conclusões do notebook 03, separando o que foi observado das hipóteses.

Gera ``deliverables/projeto01/relatorio/index.html`` com as figuras ao lado.

Uso:  python scripts/projeto01_relatorio.py
"""

from __future__ import annotations

import html
import json
import shutil
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES, FIGS = ROOT / "outputs" / "tables", ROOT / "outputs" / "figures" / "projeto01"
OUT = ROOT / "deliverables" / "projeto01" / "relatorio"
TAG = "2026_AbuDhabi_Q_HAD_VER"
TOL_M = 20


def br(x, nd=3, sign=True):
    if pd.isna(x):
        return "—"
    s = f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"
    return s.replace(".", ",").replace("-", "−")


def lap(s):
    return f"{int(s // 60)}:{s % 60:06.3f}".replace(".", ",")


def fig(name, alt, caption):
    return (f'<figure><img class="lt" src="{name}_claro.png" alt="{html.escape(alt)}">'
            f'<img class="dk" src="{name}_escuro.png" alt="{html.escape(alt)}"><figcaption>{caption}</figcaption></figure>')


def main():
    runs = pd.read_csv(TABLES / f"{TAG}_setores_por_tentativa.csv")
    sig = pd.read_csv(TABLES / f"{TAG}_sinais_por_tentativa.csv")
    ph = pd.read_csv(TABLES / f"{TAG}_fases_curvas.csv")
    nums = json.loads((FIGS / "numeros.json").read_text())
    r = runs.loc[runs["LapTime_ref"].idxmin()]
    c = runs.loc[runs["LapTime_cmp"].idxmin()]
    gap = c["LapTime_cmp"] - r["LapTime_ref"]
    dS = [c[f"Sector{i}Time_cmp"] - r[f"Sector{i}Time_ref"] for i in (1, 2, 3)]
    n = len(runs)
    slow = {i: int((runs[f"dSector{i}"] > 0).sum()) for i in (1, 2, 3)}
    t9 = sig["T9_pickup_diff_m"]
    sp = sig["T14_T15_mean_speed_diff"]
    low = [f for f in nums["flags"]]
    in_gap = lambda d: any(f["From_m"] <= d <= f["To_m"] for f in low)

    best = f"""<table><thead><tr><th>Piloto</th><th>Volta</th><th class="n">Tempo</th><th class="n">S1</th><th class="n">S2</th><th class="n">S3</th></tr></thead><tbody>
<tr><td>Hadjar (pole)</td><td>V{int(r.LapNumber)} · {r.Part}</td><td class="n">{lap(r.LapTime_ref)}</td><td class="n">{br(r.Sector1Time_ref, 3, False)}</td><td class="n">{br(r.Sector2Time_ref, 3, False)}</td><td class="n">{br(r.Sector3Time_ref, 3, False)}</td></tr>
<tr><td>Verstappen (4º)</td><td>V{int(c.LapNumber)} · {c.Part}</td><td class="n">{lap(c.LapTime_cmp)}</td><td class="n">{br(c.Sector1Time_cmp, 3, False)}</td><td class="n">{br(c.Sector2Time_cmp, 3, False)}</td><td class="n">{br(c.Sector3Time_cmp, 3, False)}</td></tr>
<tr class="tot"><td>Diferença (VER − HAD)</td><td></td><td class="n">{br(gap)}</td><td class="n">{br(dS[0])}</td><td class="n">{br(dS[1])}</td><td class="n hl">{br(dS[2])}</td></tr></tbody></table>"""

    runs_rows = "".join(
        f'<tr><td>{x.Part} · V{int(x.LapNumber)}</td><td class="n">{lap(x.LapTime_ref)}</td><td class="n">{lap(x.LapTime_cmp)}</td>'
        f'<td class="n">{br(x.dLap)}</td><td class="n">{br(x.dSector1)}</td><td class="n">{br(x.dSector2)}</td><td class="n hl">{br(x.dSector3)}</td></tr>'
        for x in runs.itertuples())
    runs_t = f"""<div class="scroll"><table><thead><tr><th>Tentativa</th><th class="n">HAD</th><th class="n">VER</th><th class="n">Δ volta</th><th class="n">Δ S1</th><th class="n">Δ S2</th><th class="n">Δ S3</th></tr></thead><tbody>{runs_rows}
<tr class="tot"><td>VER mais lento em</td><td></td><td></td><td class="n">{int((runs.dLap > 0).sum())}/{n}</td><td class="n">{slow[1]}/{n}</td><td class="n">{slow[2]}/{n}</td><td class="n hl">{slow[3]}/{n}</td></tr></tbody></table></div>"""

    sig_rows = "".join(
        f'<tr><td>{x.Part} · V{int(x.LapNumber)}</td><td class="n">{br(x.dSector3)}</td><td class="n">{x.T9_pickup_diff_m:+.0f} m{" ●" if abs(x.T9_pickup_diff_m) > TOL_M else ""}</td>'
        f'<td class="n">{br(x.T14_T15_mean_speed_diff, 1)}</td><td class="n">{int(x.imputed_samples)}</td></tr>' for x in sig.itertuples())
    sig_t = f"""<div class="scroll"><table><thead><tr><th>Tentativa</th><th class="n">Δ S3 (s)</th><th class="n">T9 retomada</th><th class="n">T14→T15 (km/h)</th><th class="n">Amostras imputadas</th></tr></thead><tbody>{sig_rows}</tbody></table></div>
<p class="note">● = fora da tolerância de ±{TOL_M} m. Positivo na T9 = Verstappen volta a acelerar depois. Velocidade = média de Verstappen − média de Hadjar entre 4.700 e 4.960 m.</p>"""

    ph_rows = "".join(
        f'<tr><td>{x.Corner}{" *" if in_gap(x.MinSpeed_m) else ""}</td><td class="n">{x.BrakeStart_m_diff:+.0f}</td><td class="n">{x.Pickup_m_diff:+.0f}</td>'
        f'<td class="n">{x.EntrySpeed_diff:+.0f}</td><td class="n">{x.MinSpeed_diff:+.0f}</td></tr>' for x in ph.itertuples())
    ph_t = f"""<div class="scroll"><table class="stack"><thead><tr><th>Curva</th><th class="n">Início da frenagem (m)</th><th class="n">Retomada do acelerador (m)</th><th class="n">Velocidade de entrada (km/h)</th><th class="n">Velocidade mínima (km/h)</th></tr></thead><tbody>{ph_rows}</tbody></table></div>
<p class="note">VER − HAD, voltas mais rápidas. Em metros, positivo = Verstappen faz aquilo depois. Em km/h, positivo = Verstappen mais rápido. Diferenças abaixo de ~{TOL_M} m e de poucos km/h estão dentro do ruído. * = a curva cai num trecho sem amostra de Verstappen (1,92 s sem dado): não use para conclusão.</p>"""

    flags_rows = "".join(
        f'<tr><td>{"Hadjar" if f["Driver"] == "HAD" else "Verstappen"}</td><td>{html.escape(f["Issue"])}</td><td class="n">{f["From_m"]:,.0f}–{f["To_m"]:,.0f} m</td><td>{html.escape(f["Detail"])}</td></tr>'.replace(",", ".")
        for f in sorted(low, key=lambda f: f["From_m"]))

    page = (ROOT / "scripts" / "templates" / "relatorio.html").read_text()
    for k, v in {"GAP": br(gap, 3, False), "S3": br(dS[2]), "S3PCT": f"{dS[2] / gap * 100:.0f}", "N": str(n),
                 "SLOW3": str(slow[3]), "T9POS": str(int((t9 > 0).sum())), "T9LATE": str(int((t9 > TOL_M).sum())),
                 "SPNEG": str(int((sp < 0).sum())), "SPMAX": br(sp.max(), 1), "SPMIN": br(sp.min(), 1),
                 "BRMAX": f"{ph['BrakeStart_m_diff'].abs().max():.0f}", "TOL": str(TOL_M),
                 "BEST_T": best, "RUNS_T": runs_t, "SIG_T": sig_t, "PH_T": ph_t, "FLAGS_T": flags_rows,
                 "FIG_DELTA": fig("volta_delta", "Diferença acumulada ao longo da volta",
                                  "Diferença acumulada (Verstappen − Hadjar) ao longo da volta. Os pontos são âncoras oficiais e batem com a cronometragem; entre eles, a curva é estimada pela telemetria. Faixas vermelhas: dado falho."),
                 "FIG_RUNS": fig("setores_tentativas", "Diferença por setor em cada tentativa",
                                 "Cada ponto é uma tentativa pareada. À direita do zero, Verstappen mais lento."),
                 "FIG_S3": fig("setor3", "Velocidade, acelerador e diferença acumulada no setor 3",
                               "Setor 3 das voltas mais rápidas. Verde: Hadjar. Azul: Verstappen. A faixa clara marca a reta entre a T14 e a T15."),
                 "FIG_SIG": fig("sinais_t9_t14", "Sinais da T9 e da reta T14–T15 por tentativa",
                                "Os dois sinais do S3 em todas as tentativas pareadas.")}.items():
        page = page.replace("{{" + k + "}}", v)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(page)
    for p in FIGS.glob("*.png"):
        shutil.copy(p, OUT / p.name)
    print(OUT / "index.html")


if __name__ == "__main__":
    main()
