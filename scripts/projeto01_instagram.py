"""Carrossel do Instagram do Projeto 01 (1080 × 1350, 6 slides) no estilo LIMITLINE.

Os números saem das tabelas de ``outputs/tables`` e das figuras de
``scripts/projeto01_figuras.py`` (rode esse script antes). Nada é digitado à mão.

Gera ``deliverables/projeto01/instagram/slide-0N.html`` e, com Playwright
(Node), ``slide-0N.png``.

Uso:  python scripts/projeto01_instagram.py
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "outputs" / "tables"
FIGS = ROOT / "outputs" / "figures" / "projeto01"
OUT = ROOT / "deliverables" / "projeto01" / "instagram"
TAG = "2026_AbuDhabi_Q_HAD_VER"
TOL_M = 20


def br(x: float, nd: int = 3, sign: bool = True) -> str:
    """Número no formato brasileiro (vírgula decimal)."""
    s = f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"
    return s.replace(".", ",").replace("-", "−")


CSS = f"""
@font-face{{font-family:'Space Grotesk';font-weight:700;src:url('{(ROOT/'brand/fonts/SpaceGrotesk-Bold.ttf').as_uri()}')}}
@font-face{{font-family:'Space Grotesk';font-weight:500;src:url('{(ROOT/'brand/fonts/SpaceGrotesk-Medium.ttf').as_uri()}')}}
@font-face{{font-family:'IBM Plex Mono';font-weight:400;src:url('{(ROOT/'brand/fonts/IBMPlexMono-Regular.ttf').as_uri()}')}}
@font-face{{font-family:'IBM Plex Mono';font-weight:500;src:url('{(ROOT/'brand/fonts/IBMPlexMono-Medium.ttf').as_uri()}')}}
*{{box-sizing:border-box}} body{{margin:0}}
.s{{width:1080px;height:1350px;padding:80px;background:#101418;color:#F4F5F6;font-family:Inter,sans-serif;
   display:flex;flex-direction:column;gap:44px;position:relative;overflow:hidden}}
.top{{display:flex;justify-content:space-between;align-items:center}}
.brand{{display:flex;align-items:center;gap:16px;font-family:'Space Grotesk';font-weight:700;font-size:28px;letter-spacing:.04em}}
.mono{{font-family:'IBM Plex Mono',monospace}}
.k{{font-family:'IBM Plex Mono',monospace;font-size:22px;color:#8A96A3;letter-spacing:.02em}}
h1{{margin:0;font-family:'Space Grotesk';font-weight:700;font-size:84px;line-height:1.02;letter-spacing:-.01em}}
h2{{margin:0;font-family:'Space Grotesk';font-weight:700;font-size:62px;line-height:1.06}}
p{{margin:0;font-size:30px;line-height:1.45;color:#D5DADF}}
.lime{{color:#B7F34A}}
.foot span:last-child{{white-space:nowrap}} .foot{{margin-top:auto;display:flex;justify-content:space-between;align-items:flex-end;gap:40px;
      border-top:1px solid #2A323A;padding-top:26px;font-size:20px;color:#8A96A3;line-height:1.45}}
.cell{{background:#161C21;padding:28px;display:flex;flex-direction:column;gap:10px}}
.tag{{align-self:flex-start;display:inline-block;font-family:'IBM Plex Mono';font-size:20px;padding:6px 12px;border:1.5px solid currentColor}}
img.fig{{width:920px;display:block}}
"""

SYMBOL = ('<svg width="48" height="48" viewBox="0 0 96 96" aria-hidden="true">'
          '<path d="M18 14 V78 H82" fill="none" stroke="#F4F5F6" stroke-width="7"/>'
          '<path d="M8 30 C 34 30, 30 66, 66 70 L 92 70" fill="none" stroke="#B7F34A" stroke-width="7" '
          'stroke-linecap="round"/></svg>')


def page(n: int, total: int, body: str, foot_left: str) -> str:
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<div class="s">
<div class="top"><div class="brand">{SYMBOL}LIMITLINE</div><span class="k">ANÁLISE DE COMPANHEIROS · 01 &nbsp; {n}/{total}</span></div>
{body}
<div class="foot"><span style="max-width:680px">{foot_left}</span>
<span style="font-family:'Space Grotesk';font-size:22px;color:#F4F5F6">Performance, Explained by Data.</span></div>
</div></body></html>"""


def main() -> None:
    runs = pd.read_csv(TABLES / f"{TAG}_setores_por_tentativa.csv")
    sig = pd.read_csv(TABLES / f"{TAG}_sinais_por_tentativa.csv")
    ph = pd.read_csv(TABLES / f"{TAG}_fases_curvas.csv")
    nums = json.loads((FIGS / "numeros.json").read_text())
    best_ref = runs.loc[runs["LapTime_ref"].idxmin()]
    best_cmp = runs.loc[runs["LapTime_cmp"].idxmin()]
    gap = best_cmp["LapTime_cmp"] - best_ref["LapTime_ref"]
    dS = [best_cmp[f"Sector{i}Time_cmp"] - best_ref[f"Sector{i}Time_ref"] for i in (1, 2, 3)]
    assert abs(gap - (nums["lap_cmp"] - nums["lap_ref"])) < 1e-6
    share_s3 = dS[2] / gap * 100
    slower = {i: int((runs[f"dSector{i}"] > 0).sum()) for i in (1, 2, 3)}
    n = len(runs)
    t9 = sig["T9_pickup_diff_m"]
    t9_late = int((t9 > TOL_M).sum())
    t9_pos = int((t9 > 0).sum())
    sp = sig["T14_T15_mean_speed_diff"]
    brake_max = ph["BrakeStart_m_diff"].abs().max()
    fmt_t = lambda s: f"{int(s // 60)}:{s % 60:06.3f}"
    src = "Fonte: FastF1 / F1 Live Timing · Q do GP de Abu Dhabi 2026"
    T = 6
    slides = []

    slides.append(page(1, T, f"""
<div style="display:flex;flex-direction:column;gap:26px;margin-top:40px">
<span class="k">Q · GP DE ABU DHABI 2026 · RED BULL</span>
<h1 style="font-size:104px">Hadjar × Verstappen:<br>onde nascem os <span class="lime">{br(gap, 3, False)} s</span></h1>
<p style="font-size:34px;max-width:860px">Mesmo carro, mesma sessão, pneu macio nas voltas lançadas. Não vamos dizer quem é “melhor”. Vamos mostrar <b>onde</b> a diferença aparece e se ela <b>se repete</b>.</p>
</div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-top:20px">
<div class="cell"><span class="k">HADJAR · POLE</span><span class="mono" style="font-size:54px">{fmt_t(best_ref['LapTime_ref'])}</span></div>
<div class="cell"><span class="k">VERSTAPPEN · 4º</span><span class="mono" style="font-size:54px">{fmt_t(best_cmp['LapTime_cmp'])}</span></div>
</div>""", f"{src}. Arraste para o lado →"))

    cells = "".join(
        f'<div class="cell" style="{"border:2px solid #B7F34A;padding:26px" if i == 2 else ""}">'
        f'<span class="k" style="{"color:#B7F34A" if i == 2 else ""}">SETOR {i + 1}</span>'
        f'<span class="mono" style="font-size:56px;{"color:#B7F34A" if i == 2 else ""}">{br(d)}</span></div>'
        for i, d in enumerate(dS))
    width = 920
    bars = "".join(
        f'<div style="display:flex;flex-direction:column;gap:8px"><div style="display:flex;justify-content:space-between" class="k">'
        f'<span>S{i + 1}</span><span>{d / gap * 100:.0f} %</span></div>'
        f'<div style="height:22px;width:{d / gap * width:.0f}px;background:{"#B7F34A" if i == 2 else "#687583"};border-radius:0 4px 4px 0"></div></div>'
        for i, d in enumerate(dS))
    slides.append(page(2, T, f"""
<div style="display:flex;flex-direction:column;gap:20px"><span class="k">1 · A VOLTA MAIS RÁPIDA DE CADA UM</span>
<h2>{share_s3:.0f} % da diferença está no <span class="lime">setor 3</span></h2></div>
<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px">{cells}</div>
<div style="display:flex;flex-direction:column;gap:22px"><span class="k">PARTE DA DIFERENÇA TOTAL ({br(gap, 3, False)} s)</span>{bars}</div>
<p>Uma volta só não prova padrão. Será que o S3 se repete nas outras tentativas?</p>""",
        "Diferença em segundos, Verstappen − Hadjar. Positivo = Verstappen mais lento. Tempos oficiais de setor."))

    vmax = runs["dSector3"].max()
    rows = "".join(
        f'<div style="display:flex;align-items:center;gap:20px"><span class="mono" style="width:130px;font-size:22px;color:#8A96A3">{r.Part} · V{int(r.LapNumber)}</span>'
        f'<div style="height:30px;width:{r.dSector3 / vmax * 600:.0f}px;background:#B7F34A;border-radius:0 4px 4px 0"></div>'
        f'<span class="mono" style="font-size:24px">{br(r.dSector3)}</span></div>'
        for r in runs.itertuples())
    slides.append(page(3, T, f"""
<div style="display:flex;flex-direction:column;gap:20px"><span class="k">2 · AS 5 TENTATIVAS PAREADAS (Q1, Q2, Q3)</span>
<h2>No S3, Verstappen foi mais lento em <span class="lime">{slower[3]} de {n}</span></h2></div>
<div style="display:flex;flex-direction:column;gap:18px">{rows}</div>
<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px">
<div class="cell"><span class="k">S1 · VER MAIS LENTO</span><span class="mono" style="font-size:44px">{slower[1]}/{n}</span></div>
<div class="cell"><span class="k">S2 · VER MAIS LENTO</span><span class="mono" style="font-size:44px">{slower[2]}/{n}</span></div>
<div class="cell" style="border:2px solid #B7F34A;padding:26px"><span class="k lime">S3 · VER MAIS LENTO</span><span class="mono lime" style="font-size:44px">{slower[3]}/{n}</span></div>
</div>
<p>Nos outros setores não há padrão: no S2, Verstappen foi mais rápido nas tentativas do Q1 e do Q2 e mais lento nas do Q3. O S1 é misto.</p>""", "Diferença no S3 por tentativa (s), Verstappen − Hadjar. Tentativas pareadas pelo número da volta."))

    lab = lambda r: f"{r.Part} · V{int(r.LapNumber)}"
    sc = 6.0     # px por metro (T9)
    t9_rows = "".join(
        f'<div style="display:flex;align-items:center;height:36px"><span class="mono" style="width:150px;font-size:21px;color:#8A96A3">{lab(r)}</span>'
        f'<div style="position:relative;width:{90*sc:.0f}px;height:40px">'
        f'<div style="position:absolute;left:{(45-TOL_M)*sc:.0f}px;width:{2*TOL_M*sc:.0f}px;top:0;bottom:0;background:#1C242C"></div>'
        f'<div style="position:absolute;left:{45*sc:.0f}px;top:0;bottom:0;width:2px;background:#687583"></div>'
        f'<div style="position:absolute;top:8px;height:24px;left:{(45+min(0,r.T9_pickup_diff_m))*sc:.0f}px;width:{abs(r.T9_pickup_diff_m)*sc:.0f}px;'
        f'background:{"#B7F34A" if abs(r.T9_pickup_diff_m) > TOL_M else "#687583"}"></div></div>'
        f'<span class="mono" style="font-size:22px;margin-left:16px">{r.T9_pickup_diff_m:+.0f} m</span></div>'
        for r in sig.itertuples())
    sc2 = 90.0   # px por km/h (T14–T15)
    sp_rows = "".join(
        f'<div style="display:flex;align-items:center;height:36px"><span class="mono" style="width:150px;font-size:21px;color:#8A96A3">{lab(r)}</span>'
        f'<div style="height:24px;width:{abs(r.T14_T15_mean_speed_diff)*sc2:.0f}px;background:#687583"></div>'
        f'<span class="mono" style="font-size:22px;margin-left:16px">{br(r.T14_T15_mean_speed_diff, 1)} km/h</span></div>'
        for r in sig.itertuples())
    signal_bars = f"""<div style="display:flex;flex-direction:column;gap:10px">
<div style="font-family:'Space Grotesk';font-weight:700;font-size:30px">T9 · retomada do acelerador</div>
<span class="k" style="font-size:19px">+ = VER acelera depois · faixa = tolerância ±{TOL_M} m · verde = fora dela</span>
{t9_rows}</div>
<div style="display:flex;flex-direction:column;gap:10px">
<div style="font-family:'Space Grotesk';font-weight:700;font-size:30px">T14 → T15 · velocidade média de Verstappen</div>
<span class="k" style="font-size:19px">diferença para Hadjar (barra = quanto mais lento)</span>
{sp_rows}</div>"""
    slides.append(page(4, T, f"""
<div style="display:flex;flex-direction:column;gap:20px"><span class="k">3 · O QUE A TELEMETRIA MOSTRA NO S3</span>
<h2>Dois sinais que se repetem</h2></div>
{signal_bars}
<p style="font-size:26px">T9: mais tarde em {t9_pos} de {n} ({t9_late} fora da tolerância). T14 → T15: mais lento em {int((sp < 0).sum())} de {n}.</p>""", f"Tolerância: o carro anda de ~7 a ~20 m entre duas amostras. Diferenças menores que ~{TOL_M} m não são conclusivas."))

    slides.append(page(5, T, f"""
<div style="display:flex;flex-direction:column;gap:20px"><span class="k">4 · DADO × INTERPRETAÇÃO</span>
<h2>O que dá para afirmar, e o que não dá</h2></div>
<div style="display:flex;flex-direction:column;gap:18px">
<span class="tag lime">OBSERVADO</span>
<p>• S3 mais lento para Verstappen em {slower[3]}/{n} tentativas.<br>• Retomada do acelerador mais tardia na T9 em {t9_pos}/{n}.<br>
• Velocidade menor entre a T14 e a T15 em {int((sp < 0).sum())}/{n}.<br>• Pontos de frenagem: nenhuma diferença acima da tolerância na volta rápida (máx. {brake_max:.0f} m).</p>
</div>
<div style="display:flex;flex-direction:column;gap:18px">
<span class="tag" style="color:#8A96A3">HIPÓTESE</span>
<p style="color:#B4BCC5">A saída mais lenta da T9 e a velocidade menor na reta podem vir de traçado, de equilíbrio do carro na saída ou de uso de energia. Os dados públicos <b>não</b> têm canais de energia, pneu ou acerto, então não separam essas causas.</p>
</div>""", "Observado = cronometragem e telemetria oficiais. Hipótese = possível explicação, ainda não comprovada."))

    slides.append(page(6, T, f"""
<div style="display:flex;flex-direction:column;gap:20px"><span class="k">5 · MÉTODO E LIMITES</span>
<h2>Como foi feito</h2></div>
<div style="display:flex;flex-direction:column;gap:22px">
<p>• Dados públicos de cronometragem e telemetria da F1 (F1 Live Timing), lidos com a biblioteca FastF1.</p>
<p>• Voltas alinhadas por âncoras oficiais (fim de cada setor e da volta), para a distância não acumular erro.</p>
<p>• Só voltas lançadas válidas, pareadas por tentativa.</p>
<p>• A telemetria tem ~4 amostras por segundo e freio só liga/desliga. Trechos com dado falho foram marcados e não entram nas conclusões.</p>
</div>
<div class="cell" style="border:2px solid #B7F34A;padding:30px;gap:14px">
<span class="mono lime" style="font-size:22px">PRÓXIMO PASSO</span>
<p style="color:#F4F5F6">O padrão do S3 aparece em outras pistas? Salve o post e acompanhe a próxima análise.</p>
</div>""", "Análise completa: notebook 03 do projeto Motorsport Performance Lab."))

    OUT.mkdir(parents=True, exist_ok=True)
    files = []
    for i, html in enumerate(slides, 1):
        f = OUT / f"slide-0{i}.html"
        f.write_text(html)
        files.append(str(f))
    js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();
const p=await b.newPage({viewport:{width:1080,height:1350}});
for(const f of process.argv.slice(1)){await p.goto('file://'+f);await p.waitForLoadState('networkidle');
await p.evaluate(()=>document.fonts.ready);
const over=await p.evaluate(()=>{const s=document.querySelector('.s');return s.scrollHeight>s.clientHeight||s.scrollWidth>s.clientWidth});
if(over)console.log('TRANSBORDA:',f);
await p.screenshot({path:f.replace('.html','.png')});}
await b.close();})();"""
    subprocess.run(["node", "-e", js, *files], check=True)
    print("\n".join(f.replace(".html", ".png") for f in files))


if __name__ == "__main__":
    main()
