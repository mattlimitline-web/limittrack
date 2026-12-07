"""Gera os arquivos de logo da LIMITLINE (SVG) a partir de uma única definição.

O texto do logo é convertido em contornos (paths) com a fonte Space Grotesk
Bold de ``brand/fonts``. Assim o SVG fica igual em qualquer computador, mesmo
sem a fonte instalada.

Uso:  python brand/build_logos.py
"""

from __future__ import annotations

from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).parent
OUT = HERE / "logo"
FONTS = HERE / "fonts"

GRAPHITE, WHITE, LIME, GRAY = "#101418", "#F4F5F6", "#B7F34A", "#687583"
LIME_ON_LIGHT = "#5E8C12"     # verde do símbolo em fundo claro (contraste 3,67:1)
GRAY_TEXT_DARK = "#8A96A3"    # cinza para texto pequeno sobre o grafite (6,14:1)
GRAY_TEXT_LIGHT = "#4F5A66"   # cinza para texto pequeno sobre o branco


def symbol(frame: str, curve: str, sw: float = 6) -> str:
    """Símbolo A (Apex Line), em uma grade de 96 × 96.

    O "L" é o limite da pista (zebra interna). A curva toca o canto como a
    trajetória toca o ápice.
    """
    return (f'<path d="M18 14 V78 H82" fill="none" stroke="{frame}" stroke-width="{sw}"/>'
            f'<path d="M8 30 C 34 30, 30 66, 66 70 L 92 70" fill="none" stroke="{curve}" '
            f'stroke-width="{sw}" stroke-linecap="round"/>')


def text_path(text: str, font_file: str, size: float, x: float, baseline: float,
              tracking: float = 0.0, anchor: str = "start") -> tuple[str, float]:
    """Converte ``text`` em um atributo ``d`` de path. Retorna (d, largura)."""
    font = TTFont(FONTS / font_file)
    gs, cmap = font.getGlyphSet(), font.getBestCmap()
    scale = size / font["head"].unitsPerEm
    names = [cmap[ord(c)] for c in text]
    advances = [gs[n].width * scale for n in names]
    width = sum(advances) + tracking * (len(text) - 1)
    cx = x - width / 2 if anchor == "middle" else x
    pen = SVGPathPen(gs)
    for n, adv in zip(names, advances):
        gs[n].draw(TransformPen(pen, (scale, 0, 0, -scale, cx, baseline)))
        cx += adv + tracking
    return pen.getCommands(), width


def write(name: str, w: int, h: int, body: str) -> None:
    (OUT / name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
                            f'width="{w}" height="{h}" role="img" aria-label="LIMITLINE">{body}</svg>\n')


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    themes = {"escuro": (GRAPHITE, WHITE, LIME, GRAY_TEXT_DARK),
              "claro": (WHITE, GRAPHITE, LIME_ON_LIGHT, GRAY_TEXT_LIGHT)}
    for t, (bg, ink, curve, sub) in themes.items():
        # símbolo com fundo e transparente
        write(f"simbolo-{t}.svg", 96, 96, f'<rect width="96" height="96" fill="{bg}"/>' + symbol(ink, curve))
        write(f"simbolo-transparente-fundo-{t}.svg", 96, 96, symbol(ink, curve))
        # avatar circular (foto de perfil): símbolo ocupa ~63 % do diâmetro
        write(f"avatar-{t}.svg", 320, 320, f'<circle cx="160" cy="160" r="160" fill="{bg}"/>'
              f'<g transform="translate(59.2 59.2) scale(2.1)">{symbol(ink, curve, 7)}</g>')
        # horizontal: símbolo + palavra
        d, wd = text_path("LIMITLINE", "SpaceGrotesk-Bold.ttf", 50, 0, 0, tracking=2)
        W = int(132 + wd + 32)
        d, _ = text_path("LIMITLINE", "SpaceGrotesk-Bold.ttf", 50, 132, 82, tracking=2)
        write(f"logo-horizontal-{t}.svg", W, 128, f'<rect width="{W}" height="128" fill="{bg}"/>'
              f'<g transform="translate(16 16)">{symbol(ink, curve, 7)}</g><path d="{d}" fill="{ink}"/>')
        # vertical: símbolo, palavra e assinatura
        d1, _ = text_path("LIMITLINE", "SpaceGrotesk-Bold.ttf", 40, 180, 210, tracking=2, anchor="middle")
        d2, _ = text_path("PERFORMANCE, EXPLAINED BY DATA.", "IBMPlexMono-Regular.ttf", 13, 180, 244,
                          tracking=0.5, anchor="middle")
        write(f"logo-vertical-{t}.svg", 360, 290, f'<rect width="360" height="290" fill="{bg}"/>'
              f'<g transform="translate(120 32) scale(1.25)">{symbol(ink, curve)}</g>'
              f'<path d="{d1}" fill="{ink}"/><path d="{d2}" fill="{sub}"/>')
    # monocromáticos (uma cor só: carimbo, gravação, marca-d'água)
    write("simbolo-mono-branco.svg", 96, 96, symbol(WHITE, WHITE))
    write("simbolo-mono-grafite.svg", 96, 96, symbol(GRAPHITE, GRAPHITE))
    d, wd = text_path("LIMITLINE", "SpaceGrotesk-Bold.ttf", 50, 132, 82, tracking=2)
    W = int(132 + wd + 32)
    for t, c in (("branco", WHITE), ("grafite", GRAPHITE)):
        write(f"logo-horizontal-mono-{t}.svg", W, 128,
              f'<g transform="translate(16 16)">{symbol(c, c, 7)}</g><path d="{d}" fill="{c}"/>')
    print("\n".join(sorted(p.name for p in OUT.glob("*.svg"))))


if __name__ == "__main__":
    main()
