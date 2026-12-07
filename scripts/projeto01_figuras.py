"""Figuras do Projeto 01 (Hadjar × Verstappen, Q Abu Dhabi 2026) no estilo LIMITLINE.

Gera, em ``outputs/figures/projeto01/``, cada figura em dois temas:
``*_escuro.png`` (Instagram, site) e ``*_claro.png`` (relatório).

Todos os números vêm dos dados reais da sessão (FastF1, já em cache) e dos
mesmos cálculos do notebook 03. Nada aqui é estimado à mão.

Uso:  python scripts/projeto01_figuras.py
"""

from __future__ import annotations

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from motorsport_lab import brand, data, laps as L, telemetry as T
from motorsport_lab.config import FIGURES_DIR, TABLES_DIR, ensure_output_dirs, setup_cache

YEAR, EVENT, SESSION, REF, CMP = 2026, "Abu Dhabi", "Q", "HAD", "VER"
NAMES = {REF: "Hadjar", CMP: "Verstappen"}
OUT = FIGURES_DIR / "projeto01"
TOL_M = 20          # tolerância de posição (m), explicada no notebook 03, seção 4
T1415 = (4700, 4960)  # trecho de reta entre a T14 e a T15 (m, escala da referência)


def load():
    setup_cache()
    ensure_output_dirs()
    s = data.load_session(YEAR, EVENT, SESSION)
    corners = s.get_circuit_info().corners
    lr, lc = s.laps.pick_drivers(REF).pick_fastest(), s.laps.pick_drivers(CMP).pick_fastest()
    tr, tc = T.lap_telemetry(lr), T.lap_telemetry(lc)
    dist = {REF: tr["Distance"].to_numpy(), CMP: T.to_reference_distance(tc, tr)}
    flags = pd.concat([T.data_quality_flags(tr).assign(Driver=REF),
                       T.data_quality_flags(tc).assign(Driver=CMP)], ignore_index=True)
    m = flags["Driver"] == CMP
    for col in ("From_m", "To_m"):
        flags.loc[m, col] = np.interp(flags.loc[m, col], tc["Distance"], dist[CMP])
    return dict(session=s, corners=corners, lap_ref=lr, lap_cmp=lc, tel={REF: tr, CMP: tc}, dist=dist,
                delta=T.delta_time(tr, tc), sector_m=list(T._sector_knots(tr)[1:3]),
                low=list(zip(flags["From_m"], flags["To_m"])), flags=flags,
                runs=L.paired_push_laps(s, REF, CMP),
                signals=pd.read_csv(TABLES_DIR / f"{YEAR}_{EVENT.replace(' ', '')}_{SESSION}_{REF}_{CMP}_sinais_por_tentativa.csv"))


def _corner_ticks(ax, corners, lo, hi, th):
    y0 = ax.get_ylim()[0]
    for lab, d in zip(T.corner_labels(corners), corners["Distance"]):
        if lo <= d <= hi:
            ax.text(d, y0, lab, ha="center", va="bottom", fontsize=9, color=th.ink_2, **brand.MONO)


def _merge(intervals, gap=5):
    out = []
    for a, b in sorted(intervals):
        if out and a <= out[-1][1] + gap:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def _shade_low(axes, low, lo, hi, th, label_ax=None):
    for a, b in _merge(low):
        if b < lo or a > hi:
            continue
        for ax in axes:
            ax.axvspan(max(a, lo), min(b, hi), color=th.issue_fill, lw=0, zorder=0)
        if label_ax is not None:
            label_ax.text((max(a, lo) + min(b, hi)) / 2, label_ax.get_ylim()[1], "dado\nfalho",
                          ha="center", va="top", fontsize=8, color=th.ink_2)


def fig_setor3(d, th):
    """S3: velocidade, acelerador e delta acumulado, com T9 e T14–T15 marcados."""
    lo, hi = d["sector_m"][1] - 40, d["dist"][REF].max()
    fig, axes = plt.subplots(3, 1, sharex=True, figsize=(9.6, 8.4),
                             gridspec_kw={"height_ratios": [3, 1.3, 1.8], "hspace": .12})
    cols = {REF: th.driver_a, CMP: th.driver_b}
    for drv, tel in d["tel"].items():
        x = d["dist"][drv]
        axes[0].plot(x, tel["Speed"], color=cols[drv], lw=2.2)
        axes[1].plot(x, tel["Throttle"], color=cols[drv], lw=1.8)
    dl = d["delta"]
    axes[2].plot(dl["Distance"], dl["Delta"], color=th.ink, lw=2)
    axes[2].axhline(0, color=th.ink_2, lw=.8)
    for ax in axes:
        ax.axvspan(*T1415, color=th.accent_fill, lw=0, zorder=0)
    axes[0].set_xlim(lo, hi)
    axes[0].set_ylim(80, 300)
    # rótulos diretos no fim das linhas (além da legenda no título)
    for drv in (REF, CMP):
        x, y = d["dist"][drv], d["tel"][drv]["Speed"].to_numpy()
        k = np.searchsorted(x, 4880)
        axes[0].annotate(NAMES[drv], (x[k], y[k]), xytext=(0, 10 if drv == REF else -18),
                         textcoords="offset points", ha="center", fontsize=10, color=th.ink, weight="bold")
    axes[0].text(np.mean(T1415), 296, "T14 → T15", ha="center", va="top", fontsize=9, color=th.ink_2,
                 **brand.MONO)
    _corner_ticks(axes[0], d["corners"], lo, hi, th)
    _shade_low(axes, d["low"], lo, hi, th, label_ax=axes[1])
    axes[0].set_ylabel("Velocidade (km/h)")
    axes[1].set_ylabel("Acelerador (%)")
    axes[1].set_ylim(-5, 108)
    axes[2].set_ylabel("Diferença acumulada (s)")
    axes[2].set_xlabel("Distância na volta (m)")
    end = dl["Delta"].iloc[-1]
    axes[2].annotate(f"+{end:.3f} s", (dl["Distance"].iloc[-1], end), xytext=(-6, 0),
                     textcoords="offset points", ha="right", va="center", fontsize=11, color=th.ink,
                     **brand.MONO)
    axes[2].text(lo + 10, axes[2].get_ylim()[1], "acima de 0 = Verstappen atrás", va="top", fontsize=9,
                 color=th.ink_2)
    fig.suptitle("Setor 3 · volta mais rápida de cada um", x=.09, y=.955, ha="left", fontsize=15,
                 **brand.TITLE, color=th.ink)
    fig.text(.09, .915, f"Hadjar V{int(d['lap_ref']['LapNumber'])} 1:23.956   ·   "
             f"Verstappen V{int(d['lap_cmp']['LapNumber'])} 1:24.164", fontsize=10, color=th.ink_2,
             **brand.MONO)
    fig.text(.09, .012, "Faixas vermelhas: trecho com dado falho (intervalo sem amostra ou velocidade travada). "
             "Ali a curva de diferença não é confiável.", fontsize=8.5, color=th.ink_2)
    fig.subplots_adjust(top=.89, left=.09, right=.97, bottom=.1)
    return fig


def fig_volta_delta(d, th):
    """Delta acumulado na volta inteira, com os três setores."""
    dl = d["delta"]
    fig, ax = plt.subplots(figsize=(9.6, 4.2))
    knots = [0, *d["sector_m"], dl["Distance"].iloc[-1]]
    ax.axvspan(knots[2], knots[3], color=th.accent_fill, lw=0, zorder=0)
    ax.plot(dl["Distance"], dl["Delta"], color=th.ink, lw=2)
    ax.axhline(0, color=th.ink_2, lw=.8)
    anchors = dl.attrs.get("anchors_m", [])
    ay = np.interp(anchors, dl["Distance"], dl["Delta"])
    ax.scatter(anchors, ay, s=46, color=th.accent, edgecolor=th.bg, linewidth=2, zorder=3)
    for i, (a, b) in enumerate(zip(knots, knots[1:]), 1):
        ax.text((a + b) / 2, .205, f"S{i}", ha="center", fontsize=11, color=th.ink_2, **brand.MONO)
        if i < 3:
            ax.axvline(b, color=th.grid, lw=1)
    _shade_low([ax], d["low"], 0, knots[-1], th)
    ax.set_ylim(-.17, .24)
    ax.set_xlim(0, knots[-1] + 60)
    ax.set_ylabel("Diferença acumulada (s)")
    ax.set_xlabel("Distância na volta (m)")
    ax.annotate(f"+{dl['Delta'].iloc[-1]:.3f} s", (anchors[-1], ay[-1]), xytext=(-10, 4),
                textcoords="offset points", ha="right", fontsize=11, **brand.MONO, color=th.ink)
    ax.set_title("Onde a diferença acumula · Verstappen − Hadjar", **brand.TITLE, pad=14)
    fig.text(.012, .015, "Pontos: âncoras oficiais (fim de setor e de volta). Entre elas, estimativa pela telemetria.",
             fontsize=8.5, color=th.ink_2)
    fig.tight_layout(rect=(0, .04, 1, 1))
    return fig


def fig_setores_tentativas(d, th):
    runs = d["runs"]
    fig, ax = plt.subplots(figsize=(9.6, 4.0))
    labels = (runs["Part"].fillna("") + " V" + runs["LapNumber"].astype(str)).to_numpy()
    for y, col in enumerate(["dSector1", "dSector2", "dSector3"]):
        v = runs[col].to_numpy()
        c = th.accent if col == "dSector3" else th.ink_2
        ax.scatter(v, [y] * len(v), s=80, color=c, edgecolor=th.bg, linewidth=2, zorder=3)
        ax.text(1.01, y, f"VER mais lento\nem {(v > 0).sum()}/{len(v)}", transform=ax.get_yaxis_transform(),
                va="center", fontsize=9.5, color=th.ink)
        if col != "dSector3":       # rótulos só no S3 (a história); S1 e S2 estão na tabela
            continue
        for k, i in enumerate(np.argsort(v)):
            ax.annotate(labels[i], (v[i], y), xytext=(0, 11 if k % 2 == 0 else -18), textcoords="offset points",
                        ha="center", fontsize=8, color=th.ink_2, **brand.MONO)
    ax.axvline(0, color=th.ink_2, lw=1)
    ax.set_yticks(range(3), ["S1", "S2", "S3"], **brand.MONO)
    ax.set_ylim(-.6, 2.7)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Diferença no setor (s): Verstappen − Hadjar   → Verstappen mais lento")
    ax.set_title("O setor 3 se repete em todas as tentativas", **brand.TITLE, pad=12)
    fig.tight_layout()
    return fig


def fig_sinais(d, th):
    """T9 (retomada do acelerador) e T14–T15 (velocidade média) por tentativa."""
    s = d["signals"]
    labels = (s["Part"].fillna("") + " V" + s["LapNumber"].astype(str)).tolist()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.6, 4.0), sharey=True)
    y = np.arange(len(s))
    v1 = s["T9_pickup_diff_m"].to_numpy()
    a1.axvspan(-TOL_M, TOL_M, color=th.grid, alpha=.6, lw=0)
    a1.text(0, -.85, "tolerância ±20 m", ha="center", fontsize=8.5, color=th.ink_2)
    a1.barh(y, v1, height=.55, color=[th.accent if abs(x) > TOL_M else th.ink_2 for x in v1])
    for yi, x in zip(y, v1):
        a1.text(x + (2 if x > 0 else -2), yi, f"{x:+.0f} m", va="center", ha="left" if x > 0 else "right",
                fontsize=9, **brand.MONO, color=th.ink)
    a1.set_xlim(-45, 45)
    a1.set_title("T9 · retomada do acelerador", **brand.TITLE, fontsize=12)
    a1.set_xlabel("+ = Verstappen acelera depois (m)\nverde = fora da tolerância")
    v2 = s["T14_T15_mean_speed_diff"].to_numpy()
    a2.barh(y, v2, height=.55, color=th.ink_2)
    a2.text(-3, -.85, f"negativa em {(v2 < 0).sum()} de {len(v2)}", ha="center", fontsize=8.5, color=th.ink_2)
    for yi, x in zip(y, v2):
        a2.text(x - .12, yi, f"{x:+.1f}", va="center", ha="right", fontsize=9, **brand.MONO, color=th.ink)
    a2.set_xlim(-6, .5)
    a2.axvline(0, color=th.ink_2, lw=1)
    a2.set_title("T14 → T15 · velocidade média", **brand.TITLE, fontsize=12)
    a2.set_xlabel("Verstappen − Hadjar (km/h)")
    a1.set_yticks(y, labels, **brand.MONO)
    a1.invert_yaxis()
    a1.set_ylim(len(s) - .4, -1.2)
    for a in (a1, a2):
        a.grid(axis="y", visible=False)
    fig.tight_layout()
    return fig


def main():
    d = load()
    OUT.mkdir(parents=True, exist_ok=True)
    figs = {"setor3": fig_setor3, "volta_delta": fig_volta_delta,
            "setores_tentativas": fig_setores_tentativas, "sinais_t9_t14": fig_sinais}
    for th in (brand.DARK, brand.LIGHT):
        brand.apply(th)
        for name, fn in figs.items():
            f = fn(d, th)
            f.savefig(OUT / f"{name}_{th.name}.png", dpi=200)
            plt.close(f)
    # números usados nos textos dos entregáveis (para conferência)
    summary = {"lap_ref": d["lap_ref"]["LapTime"].total_seconds(), "lap_cmp": d["lap_cmp"]["LapTime"].total_seconds(),
               "delta_end": float(d["delta"]["Delta"].iloc[-1]),
               "low_quality_m": [[round(a), round(b)] for a, b in d["low"]],
               "flags": d["flags"].round(2).to_dict("records")}
    (OUT / "numeros.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False, default=str))
    print(json.dumps(summary, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
