"""Identidade visual LIMITLINE para os gráficos (Matplotlib).

Decisões
--------
* **Cores dos pilotos.** Os dois pilotos ganham cores com o mesmo peso
  visual (mesma faixa de luminosidade), para que nenhum deles pareça
  "destacado" pelo gráfico. O par foi validado no script de paleta da skill de
  dataviz: diferença para daltonismo ΔE ≥ 27 e contraste ≥ 3:1 com o fundo.

  - tema escuro (fundo #101418): ``#7AAD22`` (verde) e ``#3F95EC`` (azul);
  - tema claro (fundo #F4F5F6): ``#5E8C12`` (verde) e ``#1F6FC9`` (azul).

* **Limit Lime (#B7F34A).** É claro demais para uma série de dados ao lado
  de outra cor (fica mais forte que ela). Ele fica reservado para o destaque:
  o número principal, a faixa do trecho analisado e o título.
* **Texto.** O texto usa só cores de texto (branco, cinza), nunca a cor da série.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import matplotlib as mpl
from matplotlib import font_manager

GRAPHITE, WHITE, LIME, TELEMETRY_GRAY = "#101418", "#F4F5F6", "#B7F34A", "#687583"
FONTS_DIR = Path(__file__).resolve().parents[2] / "brand" / "fonts"


@dataclass(frozen=True)
class Theme:
    name: str
    bg: str
    ink: str          # texto principal
    ink_2: str        # texto secundário (contraste ≥ 4,5:1 com o fundo)
    grid: str
    accent: str       # destaque (Limit Lime ou a versão para fundo claro)
    accent_fill: str  # faixa de destaque, bem suave
    issue_fill: str   # trecho com dado de baixa qualidade
    driver_a: str
    driver_b: str


DARK = Theme("escuro", GRAPHITE, WHITE, "#8A96A3", "#232B33", LIME, "#B7F34A1F", "#E8655A33",
             "#7AAD22", "#3F95EC")
LIGHT = Theme("claro", WHITE, GRAPHITE, "#4F5A66", "#DCE0E4", "#5E8C12", "#5E8C121F", "#E8655A2E",
              "#5E8C12", "#1F6FC9")


def register_fonts() -> None:
    """Registra Space Grotesk e IBM Plex Mono de ``brand/fonts`` (Inter já vem do sistema)."""
    for f in FONTS_DIR.glob("*.ttf"):
        font_manager.fontManager.addfont(str(f))


def apply(theme: Theme = DARK) -> None:
    """Aplica o tema a todas as figuras criadas depois desta chamada."""
    register_fonts()
    mpl.rcParams.update({
        "figure.facecolor": theme.bg, "axes.facecolor": theme.bg, "savefig.facecolor": theme.bg,
        "text.color": theme.ink, "axes.labelcolor": theme.ink_2,
        "xtick.color": theme.ink_2, "ytick.color": theme.ink_2,
        "axes.edgecolor": theme.grid, "grid.color": theme.grid, "grid.linewidth": .7,
        "axes.grid": True, "axes.axisbelow": True,
        "axes.spines.top": False, "axes.spines.right": False,
        "font.family": ["Inter", "DejaVu Sans"], "font.size": 11,
        "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "legend.frameon": False, "lines.solid_capstyle": "round",
    })


MONO = {"fontfamily": ["IBM Plex Mono", "DejaVu Sans Mono"]}
TITLE = {"fontfamily": ["Space Grotesk", "Inter"], "fontweight": "bold"}
