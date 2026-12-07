"""Post "Por que Hadjar bateu Verstappen em Yas Marina?" (carrossel 1080 × 1350).

Segue o LIMITLINE Performance Method, um passo por slide:
IDENTIFY → MEASURE → EXPLAIN → VALIDATE → COMMUNICATE.

Rode antes: scripts/projeto01_figuras.py e scripts/projeto01_custo_trechos.py.
Saída: deliverables/projeto01/post-porque/slide-0N.png

Uso:  python scripts/projeto01_post_porque.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from projeto01_instagram import CSS, SYMBOL, TABLES, TAG, TOL_M, br  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deliverables" / "projeto01" / "post-porque"
STEPS = ["", "IDENTIFY", "MEASURE", "EXPLAIN", "VALIDATE", "COMMUNICATE"]


def page(n, total, step, body, foot):
    dots = "".join(f'<span style="color:{"#B7F34A" if s == step else "#4A5560"}">{s}</span>'
                   for s in STEPS[1:])
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><style>{CSS}
.steps{{display:flex;gap:16px;font-family:'IBM Plex Mono';font-size:20px;letter-spacing:.04em}}</style></head><body>
<div class="s">
<div class="top"><div class="brand">{SYMBOL}LIMITLINE</div><span class="k">{n}/{total}</span></div>
{'<div class="steps">' + dots + '</div>' if step else ''}
{body}
<div class="foot"><span style="max-width:680px">{foot}</span>
<span style="font-family:'Space Grotesk';font-size:22px;color:#F4F5F6">Performance, Explained by Data.</span></div>
</div></body></html>"""


def lap(s):
    return f"{int(s // 60)}:{s % 60:06.3f}"


def main():
    runs = pd.read_csv(TABLES / f"{TAG}_setores_por_tentativa.csv")
    sig = pd.read_csv(TABLES / f"{TAG}_sinais_por_tentativa.csv")
    ph = pd.read_csv(TABLES / f"{TAG}_fases_curvas.csv")
    cost = pd.read_csv(TABLES / f"{TAG}_custo_por_trecho.csv")
    r, c = runs.loc[runs.LapTime_ref.idxmin()], runs.loc[runs.LapTime_cmp.idxmin()]
    gap = c.LapTime_cmp - r.LapTime_ref
    dS = [c[f"Sector{i}Time_cmp"] - r[f"Sector{i}Time_ref"] for i in (1, 2, 3)]
    n = len(runs)
    slow = {i: int((runs[f"dSector{i}"] > 0).sum()) for i in (1, 2, 3)}
    ver_best = c.LapTime_cmp
    had_below = runs[runs.LapTime_ref < ver_best]
    t9, sp = sig.T9_pickup_diff_m, sig.T14_T15_mean_speed_diff
    pr = cost[cost.run != "rápida"]
    t9c = pr.T9_saida
    brake_max = ph.BrakeStart_m_diff.abs().max()
    src = "Fonte: FastF1 / F1 Live Timing · Q do GP de Abu Dhabi 2026"
    T, S = 6, []

    S.append(page(1, T, "", f"""
<div style="display:flex;flex-direction:column;gap:30px;margin-top:60px">
<span class="k">Q · GP DE ABU DHABI 2026 · RED BULL</span>
<h1 style="font-size:100px">Por que Hadjar bateu Verstappen em Yas Marina?</h1>
<p style="font-size:34px;max-width:860px">Pole por <span class="lime">{br(gap, 3, False)} s</span>, com o mesmo carro. Respondemos em 5 passos, separando o que os dados provam do que ainda é hipótese.</p>
</div>
<div class="steps" style="font-size:22px;flex-wrap:wrap;margin-top:10px">{''.join(f'<span>{s}</span>' for s in STEPS[1:])}</div>""",
        f"{src}. Arraste para o lado →"))

    S.append(page(2, T, "IDENTIFY", f"""
<div style="display:flex;flex-direction:column;gap:20px"><span class="k">ONDE ESTÁ A DIFERENÇA?</span>
<h2>No setor 3: {dS[2] / gap * 100:.0f} % dos {br(gap, 3, False)} s</h2></div>
<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px">
{''.join(f'<div class="cell" style="{"border:2px solid #B7F34A;padding:26px" if i == 2 else ""}"><span class="k" style="{"color:#B7F34A" if i == 2 else ""}">SETOR {i + 1}</span><span class="mono" style="font-size:56px;{"color:#B7F34A" if i == 2 else ""}">{br(d)}</span></div>' for i, d in enumerate(dS))}
</div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:20px">
<div class="cell"><span class="k">HADJAR · V{int(r.LapNumber)}</span><span class="mono" style="font-size:48px">{lap(r.LapTime_ref)}</span></div>
<div class="cell"><span class="k">VERSTAPPEN · V{int(c.LapNumber)}</span><span class="mono" style="font-size:48px">{lap(ver_best)}</span></div></div>
<p>Verstappen é mais lento nos três setores na volta mais rápida, mas o S3 concentra quase dois terços da diferença.</p>""",
        "Diferença em segundos, Verstappen − Hadjar, tempos oficiais de setor. Positivo = Verstappen mais lento."))

    rows = "".join(
        f'<div style="display:flex;align-items:center;gap:20px"><span class="mono" style="width:140px;font-size:22px;color:#8A96A3">{x.Part} · V{int(x.LapNumber)}</span>'
        f'<div style="height:28px;width:{x.dSector3 / runs.dSector3.max() * 560:.0f}px;background:#B7F34A;border-radius:0 4px 4px 0"></div>'
        f'<span class="mono" style="font-size:24px">{br(x.dSector3)}</span></div>' for x in runs.itertuples())
    S.append(page(3, T, "MEASURE", f"""
<div style="display:flex;flex-direction:column;gap:20px"><span class="k">FOI SÓ UMA VOLTA?</span>
<h2>Não. O S3 se repete em <span class="lime">{slow[3]} de {n}</span> tentativas</h2></div>
<div style="display:flex;flex-direction:column;gap:16px">{rows}</div>
<p>No S1 ({slow[1]}/{n}) e no S2 ({slow[2]}/{n}) não há padrão. E Hadjar fez <b>{len(had_below)} voltas</b> mais rápidas que a melhor de Verstappen ({lap(ver_best)}): {", ".join(lap(t) for t in had_below.LapTime_ref)}.</p>""",
        "Diferença no S3 (s), Verstappen − Hadjar, por tentativa pareada pelo número da volta."))

    S.append(page(4, T, "EXPLAIN", f"""
<div style="display:flex;flex-direction:column;gap:20px"><span class="k">O QUE MUDA NA PILOTAGEM, DENTRO DO S3?</span>
<h2>Dois sinais aparecem. A frenagem, não.</h2></div>
<div class="cell" style="gap:10px;padding:24px"><span class="k lime">SINAL 1 · T9</span>
<p style="font-size:27px">Verstappen volta a acelerar depois em <b>{int((t9 > 0).sum())} de {n}</b> tentativas ({int((t9 > TOL_M).sum())} além da tolerância de ±{TOL_M} m).</p></div>
<div class="cell" style="gap:10px;padding:24px"><span class="k lime">SINAL 2 · RETA T14 → T15</span>
<p style="font-size:27px">Velocidade média menor em <b>{int((sp < 0).sum())} de {n}</b>, de {br(sp.max(), 1)} a {br(sp.min(), 1)} km/h.</p></div>
<div class="cell" style="gap:10px;padding:24px"><span class="k">FRENAGEM</span>
<p style="font-size:27px">Ninguém freou "mais tarde" de forma relevante: a maior diferença no início da frenagem foi de {brake_max:.0f} m, dentro da tolerância.</p></div>""",
        f"Tolerância de ~{TOL_M} m: é o quanto o carro anda entre duas amostras de telemetria."))

    S.append(page(5, T, "VALIDATE", f"""
<div style="display:flex;flex-direction:column;gap:20px"><span class="k">ESSES SINAIS EXPLICAM O TEMPO PERDIDO?</span>
<h2>Testamos. <span class="lime">Não dá para afirmar.</span></h2></div>
<p>Medimos quanto tempo cada trecho custou em cada tentativa:</p>
<div class="cell" style="gap:12px"><span class="k">SAÍDA DA T9 (VER − HAD)</span>
<span class="mono" style="font-size:32px">{"  ".join(br(x) for x in t9c)}</span>
<p style="font-size:26px">Muda de sinal: em {int((t9c < 0).sum())} tentativas Verstappen <b>ganhou</b> tempo ali, mesmo acelerando depois.</p></div>
<p>E o alinhamento entre as voltas tem erro de ~10 m. Em alta velocidade, 10 m valem ~0,15 s: mais que esses efeitos. Parte do S3 também cai em trechos com falha de telemetria.</p>""",
        "Custo por trecho medido pelo relógio de cada piloto. A soma dos trechos bate com o tempo oficial do S3."))

    S.append(page(6, T, "COMMUNICATE", f"""
<div style="display:flex;flex-direction:column;gap:20px"><span class="k">A RESPOSTA</span>
<h2>Hadjar não venceu numa curva. Venceu no setor 3, tentativa após tentativa.</h2></div>
<div style="display:flex;flex-direction:column;gap:16px">
<span class="tag lime">OS DADOS MOSTRAM</span>
<p>S3 mais rápido em {slow[3]}/{n} tentativas e {len(had_below)} voltas abaixo da melhor de Verstappen. Não foi uma volta de sorte.</p>
<span class="tag" style="color:#8A96A3">OS DADOS SUGEREM</span>
<p>Saída da T9 e velocidade na reta T14 → T15 como pontos de atenção.</p>
<span class="tag" style="color:#8A96A3">NÃO DÁ PARA CONCLUIR</span>
<p style="color:#B4BCC5">Em que curva exata o tempo foi construído, nem a causa: traçado, equilíbrio do carro ou uso de energia. A telemetria pública não tem esses canais.</p>
</div>""", "Próximo estudo: o padrão do S3 se repete em outras pistas? Salve e acompanhe."))

    OUT.mkdir(parents=True, exist_ok=True)
    files = []
    for i, h in enumerate(S, 1):
        f = OUT / f"slide-0{i}.html"
        f.write_text(h)
        files.append(str(f))
    js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();
const p=await b.newPage({viewport:{width:1080,height:1350}});
for(const f of process.argv.slice(1)){await p.goto('file://'+f);await p.evaluate(()=>document.fonts.ready);
const o=await p.evaluate(()=>{const s=document.querySelector('.s');return s.scrollHeight>s.clientHeight});
if(o)console.log('TRANSBORDA:',f);await p.screenshot({path:f.replace('.html','.png')});}
await b.close();})();"""
    subprocess.run(["node", "-e", js, *files], check=True)
    print("ok")


if __name__ == "__main__":
    main()
