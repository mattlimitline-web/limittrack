"""Gráficos padrão do projeto.

* **Matplotlib:** figuras estáticas para relatórios e exportação em PNG.
* **Plotly:** figuras interativas para exploração no Jupyter (zoom e hover).

As cores dos pilotos e equipes vêm de ``fastf1.plotting``. Quando dois
pilotos da mesma equipe são comparados, a cor da equipe se repete, e o
segundo piloto ganha um traço tracejado.
"""

from __future__ import annotations

import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import fastf1.plotting


def driver_style(driver: str, session, used_colors: set[str] | None = None) -> dict:
    """Cor e estilo de linha para um piloto (tracejado se a cor já foi usada)."""
    try:
        color = fastf1.plotting.get_driver_color(driver, session)
    except Exception:
        color = None
    dashed = used_colors is not None and color in used_colors
    if used_colors is not None and color:
        used_colors.add(color)
    return {"color": color, "linestyle": "--" if dashed else "-"}


def telemetry_comparison_mpl(tels: dict[str, pd.DataFrame], session=None,
                             corners: pd.DataFrame | None = None,
                             delta: pd.DataFrame | None = None, title: str = ""):
    """Painel estático: velocidade, acelerador, freio, marcha e, se houver, delta.

    Args:
        tels: ``{"VER": tel_ver, "NOR": tel_nor}`` (saída de ``telemetry.lap_telemetry``).
        corners: marca as curvas no gráfico de velocidade.
        delta: saída de ``telemetry.delta_time``. A comparação é sempre o
            segundo piloto contra o primeiro.
    """
    rows = ["Speed", "Throttle", "Brake", "nGear"] + (["Delta"] if delta is not None else [])
    ratios = {"Speed": 3, "Throttle": 1.3, "Brake": .7, "nGear": 1.2, "Delta": 1.5}
    fig, axes = plt.subplots(len(rows), 1, sharex=True, figsize=(14, 2.2 * len(rows) + 2),
                             gridspec_kw={"height_ratios": [ratios[r] for r in rows]})
    used: set[str] = set()
    for drv, tel in tels.items():
        st = driver_style(drv, session, used) if session is not None else {}
        for ax, ch in zip(axes, rows[:4]):
            y = tel[ch].astype(float) if ch == "Brake" else tel[ch]
            ax.plot(tel["Distance"], y, label=drv, linewidth=1.2, **st)
    if delta is not None:
        a = axes[-1]
        a.plot(delta["Distance"], delta["Delta"], color="0.2")
        a.axhline(0, color="0.6", linewidth=.8)
        anchors = delta.attrs.get("anchors_m", [])
        if anchors:
            import numpy as np
            ys = np.interp(anchors, delta["Distance"], delta["Delta"])
            a.scatter(anchors, ys, s=36, color="0.2", zorder=3,
                      label="âncora oficial (início, fim de setor, fim da volta)")
            a.legend(loc="upper left", fontsize=8, frameon=False)
        for lo, hi in (delta.attrs.get("low_quality_m") or []):
            for ax in axes:
                ax.axvspan(lo, hi, color="#fde2e2", zorder=0)
        names = list(tels)
        a.set_ylabel(f"Δ {names[1]}−{names[0]} (s)" if len(names) > 1 else "Δ (s)")
    labels = {"Speed": "Velocidade (km/h)", "Throttle": "Acelerador (%)",
              "Brake": "Freio (on/off)", "nGear": "Marcha"}
    for ax, ch in zip(axes, rows[:4]):
        ax.set_ylabel(labels[ch])
        ax.grid(alpha=.3)
    if corners is not None:
        from .telemetry import corner_labels
        ymin, ymax = axes[0].get_ylim()
        for lab, d in zip(corner_labels(corners), corners["Distance"]):
            axes[0].axvline(d, color="0.85", linewidth=.6, zorder=0)
            axes[0].text(d, ymin, lab, fontsize=7, ha="center", va="bottom", color="0.4")
    axes[0].legend(loc="lower right")
    axes[-1].set_xlabel("Distância (m)")
    fig.suptitle(title)
    fig.tight_layout()
    return fig


def telemetry_comparison_plotly(tels: dict[str, pd.DataFrame], session=None,
                                delta: pd.DataFrame | None = None, title: str = "") -> go.Figure:
    """Versão interativa do painel de comparação (Plotly)."""
    rows = ["Speed", "Throttle", "Brake", "nGear"] + (["Delta"] if delta is not None else [])
    fig = make_subplots(rows=len(rows), cols=1, shared_xaxes=True, vertical_spacing=.03,
                        row_heights=[3, 1.3, .7, 1.2, 1.5][:len(rows)])
    used: set[str] = set()
    for drv, tel in tels.items():
        st = driver_style(drv, session, used) if session is not None else {}
        line = {"color": st.get("color"), "dash": "dash" if st.get("linestyle") == "--" else "solid"}
        for i, ch in enumerate(rows[:4], 1):
            y = tel[ch].astype(float) if ch == "Brake" else tel[ch]
            fig.add_trace(go.Scatter(x=tel["Distance"], y=y, name=drv, legendgroup=drv,
                                     showlegend=(i == 1), line=line), row=i, col=1)
    if delta is not None:
        fig.add_trace(go.Scatter(x=delta["Distance"], y=delta["Delta"], name="Δ tempo",
                                 line={"color": "#444"}), row=len(rows), col=1)
    for i, lab in enumerate(["km/h", "Acel. %", "Freio", "Marcha", "Δ s"][:len(rows)], 1):
        fig.update_yaxes(title_text=lab, row=i, col=1)
    fig.update_xaxes(title_text="Distância (m)", row=len(rows), col=1)
    fig.update_layout(title=title, height=220 * len(rows) + 100, hovermode="x unified")
    return fig


def corner_delta_bar(seg: pd.DataFrame, ref: str, comp: str):
    """Barras de ganho e perda por curva (saída de ``time_delta_by_corner``)."""
    fig, ax = plt.subplots(figsize=(14, 4))
    colors = ["#c0392b" if v > 0 else "#27ae60" for v in seg["SegmentDelta"]]
    ax.bar(seg["Segment"], seg["SegmentDelta"], color=colors)
    ax.axhline(0, color="0.4", linewidth=.8)
    ax.set_ylabel(f"Δ tempo {comp} vs {ref} (s)\n> 0 = {comp} perde")
    ax.tick_params(axis="x", rotation=90)
    ax.grid(axis="y", alpha=.3)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Ritmo de corrida (dados da Jolpica ou de qualquer tabela Driver/Lap/Seconds)
# ---------------------------------------------------------------------------

# Paleta categórica validada (ordem fixa, nunca em ciclo). As cores servem para
# comparar poucos pilotos. As cores oficiais das equipes repetem a mesma cor
# para os dois pilotos de uma equipe.
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
INK, INK_2, GRID, NEUTRAL = "#191919", "#666666", "#e6e6e6", "#8a8a8a"


def _style_axes(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=INK_2)
    ax.yaxis.label.set_color(INK_2)
    ax.xaxis.label.set_color(INK_2)
    ax.grid(color=GRID, linewidth=.6)
    ax.set_axisbelow(True)


def _spread_labels(ys: list[float], min_gap: float) -> list[float]:
    """Afasta verticalmente os rótulos diretos que ficariam sobrepostos."""
    order = sorted(range(len(ys)), key=lambda i: ys[i])
    out = list(ys)
    for a, b in zip(order, order[1:]):
        if out[b] - out[a] < min_gap:
            out[b] = out[a] + min_gap
    return out


def lap_time_evolution(laps: pd.DataFrame, drivers: list[str], neutralized=None,
                       title: str = "", ylim_pct: float = 1.07):
    """Tempo de cada volta ao longo da corrida, para até 8 pilotos.

    As voltas de entrada e de saída do box ficam **fora da linha** (ela é
    interrompida), e cada parada aparece como ▼ no topo. As voltas
    neutralizadas (inferidas) ficam sombreadas. O eixo y é cortado em
    ``ylim_pct`` × a volta mais rápida.
    """
    if len(drivers) > len(SERIES):
        raise ValueError("No máximo 8 pilotos por gráfico. Use small multiples.")
    fig, ax = plt.subplots(figsize=(13, 5.8))
    fastest = laps["Seconds"].min()
    top = fastest * ylim_pct
    bottom = fastest * 0.995
    if neutralized is not None:
        for lap in neutralized[neutralized].index:
            ax.axvspan(lap - .5, lap + .5, color="#f0f0f0", zorder=0)
    ends = []
    for i, drv in enumerate(drivers):
        d = laps[laps["Driver"] == drv].sort_values("Lap")
        hide = d["InLap"] | d["OutLap"] | (d["Seconds"] > top)
        ax.plot(d["Lap"], d["Seconds"].mask(hide), color=SERIES[i], linewidth=2, label=drv)
        pits = d[d["InLap"]]
        ax.scatter(pits["Lap"], [top] * len(pits), marker="v", s=64, color=SERIES[i],
                   edgecolor="white", linewidth=1.5, zorder=3, clip_on=False)
        last = d[~hide].iloc[-1]
        ends.append((drv, last["Lap"], last["Seconds"]))
    ys = _spread_labels([e[2] for e in ends], (top - bottom) * 0.035)
    for (drv, x, _), y in zip(ends, ys):
        ax.annotate(drv, (x, y), xytext=(6, 0), textcoords="offset points",
                    va="center", color=INK, fontsize=9)
    ax.set_ylim(bottom, top)
    ax.set_xlabel("Volta")
    ax.set_ylabel("Tempo de volta (s)")
    ax.legend(loc="upper center", ncol=len(drivers), frameon=False, bbox_to_anchor=(.5, -.12))
    fig.suptitle(title, x=.06, ha="left", color=INK, fontsize=12)
    fig.text(.06, .925, "▼ = parada no box (voltas de entrada e saída fora da linha) · "
             "faixas cinza = voltas neutralizadas, inferidas pelo ritmo do pelotão",
             fontsize=8, color=INK_2)
    _style_axes(ax)
    fig.tight_layout(rect=(0, 0, 1, .9))
    return fig


def clean_lap_distribution(clean: pd.DataFrame, title: str = ""):
    """Distribuição das voltas limpas de cada piloto (boxplot), ordenada pela mediana.

    Cor única: o nome do piloto no eixo já identifica cada um, então a cor não
    precisa codificar nada.
    """
    order = clean.groupby("Driver")["Seconds"].median().sort_values().index.tolist()
    data = [clean.loc[clean["Driver"] == d, "Seconds"].to_numpy() for d in order]
    fig, ax = plt.subplots(figsize=(13, 5.5))
    ax.boxplot(data, tick_labels=order, widths=.55, patch_artist=True, showfliers=True,
               boxprops={"facecolor": "#cce3fd", "edgecolor": "#257de0", "linewidth": 1.2},
               medianprops={"color": "#0e3d7e", "linewidth": 2},
               whiskerprops={"color": NEUTRAL}, capprops={"color": NEUTRAL},
               flierprops={"marker": "o", "markersize": 4, "markerfacecolor": NEUTRAL,
                           "markeredgecolor": "white"})
    ax.set_ylabel("Tempo de volta (s)")
    ax.set_title(title, loc="left", color=INK)
    _style_axes(ax)
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    return fig


def pace_drop_bars(qvr: pd.DataFrame, title: str = ""):
    """Barras horizontais: diferença entre o ritmo de corrida e a melhor volta da classificação (%)."""
    d = qvr.sort_values("PaceDrop_pct", ascending=False)
    labels = [f"{drv} ({src})" if "BestFrom" in d else drv
              for drv, src in zip(d.index, d.get("BestFrom", d.index))]
    fig, ax = plt.subplots(figsize=(10, .32 * len(d) + 1.8))
    ax.barh(labels, d["PaceDrop_pct"], color="#257de0", height=.7)
    for y, v in enumerate(d["PaceDrop_pct"]):
        ax.text(v + .03, y, f"{v:.2f}%", va="center", fontsize=8, color=INK_2)
    ax.set_xlabel("Mediana na corrida vs. melhor volta na classificação (%)\n"
                  "(Q1)/(Q2)/(Q3) = sessão da melhor volta. Volta do Q1 ou do Q2 = pista menos emborrachada, comparação enviesada")
    ax.set_title(title, loc="left", color=INK)
    _style_axes(ax)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Estudo de dois pilotos (companheiros de equipe)
# ---------------------------------------------------------------------------

def speed_throttle_brake(tels: dict, distances: dict, corners: pd.DataFrame | None = None,
                         sector_m: list | None = None, xlim: tuple | None = None,
                         low_quality: list | None = None, title: str = ""):
    """Velocidade, acelerador e freio de dois pilotos na mesma escala de distância.

    Cores da paleta do projeto (não as da equipe, que seriam iguais para
    companheiros). As linhas verticais tracejadas marcam o fim dos setores.

    Args:
        tels: {piloto: telemetria}.
        distances: {piloto: distância na escala da referência} (veja
            ``telemetry.to_reference_distance``).
        sector_m: posições (m) do fim do S1 e do S2.
        low_quality: lista de (início, fim) em metros para sombrear.
    """
    fig, axes = plt.subplots(3, 1, sharex=True, figsize=(14, 8.2),
                             gridspec_kw={"height_ratios": [3, 1.4, .6]})
    for i, (drv, tel) in enumerate(tels.items()):
        d = distances[drv]
        col = SERIES[i]
        axes[0].plot(d, tel["Speed"], color=col, linewidth=1.8, label=drv)
        axes[1].plot(d, tel["Throttle"], color=col, linewidth=1.6)
        axes[2].step(d, tel["Brake"].astype(float) * (1 - .12 * i), where="post", color=col, linewidth=1.6)
    for lo, hi in (low_quality or []):
        for ax in axes:
            ax.axvspan(lo, hi, color="#fde2e2", zorder=0)
    for x in ([] if sector_m is None else list(sector_m)):
        if xlim and not (xlim[0] <= x <= xlim[1]):
            continue
        for ax in axes:
            ax.axvline(x, color=INK_2, linestyle="--", linewidth=.9)
        axes[0].text(x, axes[0].get_ylim()[1], " fim de setor", fontsize=8, color=INK_2, va="top")
    if corners is not None:
        from .telemetry import corner_labels
        lo_x, hi_x = xlim if xlim else (-np.inf, np.inf)
        ymin = axes[0].get_ylim()[0]
        for lab, dd in zip(corner_labels(corners), corners["Distance"]):
            if lo_x <= dd <= hi_x:
                axes[0].text(dd, ymin + 2, lab, fontsize=8, ha="center", va="bottom", color=INK_2)
    axes[0].set_ylabel("Velocidade (km/h)")
    axes[1].set_ylabel("Acelerador (%)")
    axes[2].set_ylabel("Freio")
    axes[2].set_yticks([])
    axes[-1].set_xlabel("Distância (m), na escala da volta de referência")
    if xlim:
        axes[0].set_xlim(*xlim)
    axes[0].legend(loc="lower right", frameon=False)
    for ax in axes:
        _style_axes(ax)
    fig.suptitle(title, x=.06, ha="left", color=INK, fontsize=12)
    fig.tight_layout()
    return fig


def sector_delta_by_run(runs: pd.DataFrame, ref: str, cmp: str, title: str = ""):
    """Diferença por setor em cada volta lançada (cmp − ref), lado a lado.

    Uma linha por setor, um ponto por tentativa, com rótulo da tentativa.
    À direita do zero = ``cmp`` mais lento.
    """
    import numpy as np
    fig, ax = plt.subplots(figsize=(11, 3.8))
    sectors = ["dSector1", "dSector2", "dSector3"]
    names = ["S1", "S2", "S3"]
    for y, col in enumerate(sectors):
        vals = runs[col].to_numpy()
        ax.scatter(vals, [y] * len(vals), s=70, color="#257de0", edgecolor="white", linewidth=1.5, zorder=3)
        slower = int((vals > 0).sum())
        ax.text(1.01, y, f"{cmp} mais lento em {slower}/{len(vals)}", transform=ax.get_yaxis_transform(),
                va="center", fontsize=9, color=INK_2)
        labels = (runs["Part"].fillna("") + " V" + runs["LapNumber"].astype(str)).to_numpy()
        for k, idx in enumerate(np.argsort(vals)):      # alterna acima/abaixo para não sobrepor
            ax.annotate(labels[idx], (vals[idx], y), xytext=(0, 9 if k % 2 == 0 else -15),
                        textcoords="offset points", ha="center", fontsize=7, color=INK_2)
    ax.axvline(0, color=INK_2, linewidth=1)
    ax.set_yticks(range(3), names)
    ax.set_ylim(-.6, 2.6)
    ax.invert_yaxis()
    ax.set_xlabel(f"Diferença no setor (s): {cmp} − {ref}  (→ {cmp} mais lento)")
    ax.set_title(title, loc="left", color=INK)
    _style_axes(ax)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    return fig
