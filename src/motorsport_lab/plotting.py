"""Gráficos padrão do projeto.

* **Matplotlib:** figuras estáticas para relatórios e exportação em PNG.
* **Plotly:** figuras interativas para exploração no Jupyter (zoom e hover).

As cores dos pilotos e equipes vêm de ``fastf1.plotting``. Quando dois
pilotos da mesma equipe são comparados, a cor da equipe se repete, e o
segundo piloto ganha um traço tracejado.
"""

from __future__ import annotations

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
