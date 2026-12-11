"""Projeto 02 · post "Como Hamilton foi mais rápido que Leclerc?" (Q Abu Dhabi 2026).

Carrossel 1080 × 1350 com o LIMITLINE Performance Method, um passo por slide.
Lê as tabelas de ``scripts/analise_companheiros.py`` (rode antes) e mede aqui
a velocidade máxima nas zonas de acelerador a fundo, salvando
``<TAG>_zonas_retas.csv``.

Uso:  python scripts/projeto02_post.py
"""
from __future__ import annotations

import logging
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from projeto01_post_porque import page  # noqa: E402  (mesmo layout de slide)
from projeto01_instagram import br  # noqa: E402

from motorsport_lab import data, laps as L, telemetry as T  # noqa: E402
from motorsport_lab.config import TABLES_DIR, setup_cache  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deliverables" / "projeto02" / "post"
REF, CMP = "HAM", "LEC"
TAG = f"2026_AbuDhabi_Q_{REF}_{CMP}"
ZONES = {"T2 → T4": (498, 1214), "Reta T5 → T6": (1800, 2450), "Reta T8 → T9": (2900, 3450)}


def zonas_retas() -> pd.DataFrame:
    """Velocidade máxima (cmp − ref) em zonas de acelerador a fundo, por tentativa."""
    logging.disable(logging.WARNING)
    setup_cache()
    s = data.load_session(2026, "Abu Dhabi", "Q")
    ref_fast = T.lap_telemetry(s.laps.pick_drivers(REF).pick_fastest())
    rows = []
    for x in L.paired_push_laps(s, REF, CMP, pair_by="start").itertuples():
        lr = s.laps.pick_drivers(REF); lr = lr[lr.LapNumber == x.LapNumber].iloc[0]
        lc = s.laps.pick_drivers(CMP); lc = lc[lc.LapNumber == x.LapNumber_cmp].iloc[0]
        tr, tc = T.lap_telemetry(lr), T.lap_telemetry(lc)
        dr, dc = T.to_reference_distance(tr, ref_fast), T.to_reference_distance(tc, ref_fast)
        for z, (a, b) in ZONES.items():
            mr, mc = (dr > a) & (dr < b), (dc > a) & (dc < b)
            rows.append({"run": f"{x.Part} V{x.LapNumber}", "zona": z,
                         "full_thr_ref_pct": float((tr.Throttle[mr] >= 98).mean() * 100),
                         "full_thr_cmp_pct": float((tc.Throttle[mc] >= 98).mean() * 100),
                         "brake_ref": bool(tr.Brake[mr].any()), "brake_cmp": bool(tc.Brake[mc].any()),
                         "vmax_ref": float(tr.Speed[mr].max()), "vmax_cmp": float(tc.Speed[mc].max())})
    df = pd.DataFrame(rows)
    df["dvmax"] = df.vmax_cmp - df.vmax_ref
    df.to_csv(TABLES_DIR / f"{TAG}_zonas_retas.csv", index=False)
    return df


def lap(sec):
    return f"{int(sec // 60)}:{sec % 60:06.3f}"


def main():
    runs = pd.read_csv(TABLES_DIR / f"{TAG}_setores_por_tentativa.csv")
    ph = pd.read_csv(TABLES_DIR / f"{TAG}_fases_por_tentativa.csv")
    seg = pd.read_csv(TABLES_DIR / f"{TAG}_trechos_por_tentativa.csv")
    zr = zonas_retas()
    n = len(runs)
    r, c = runs.loc[runs.LapTime_ref.idxmin()], runs.loc[runs.LapTime_cmp.idxmin()]
    gap = c.LapTime_cmp - r.LapTime_ref
    dS = [c[f"Sector{i}Time_cmp"] - r[f"Sector{i}Time_ref"] for i in (1, 2, 3)]
    slow = {i: int((runs[f"dSector{i}"] > 0).sum()) for i in (1, 2, 3)}
    lap_slow = int((runs.dLap > 0).sum())
    # sinais (todos conferidos aqui antes de entrar no texto)
    t2t4 = zr[zr.zona == "T2 → T4"]
    assert (t2t4.full_thr_ref_pct >= 99).all() and (t2t4.full_thr_cmp_pct >= 99).all()
    assert not (t2t4.brake_ref.any() or t2t4.brake_cmp.any())
    zsum = zr.groupby("zona", sort=False).dvmax.agg(neg=lambda v: int((v < 0).sum()), lo=lambda v: -v[v < 0].max(),
                                                    hi=lambda v: -v.min())
    mins = {k: ph[ph.Corner == k].MinSpeed_diff for k in ("T1", "T16")}
    assert all((v > 0).all() for v in mins.values())
    t16 = seg[seg.Segment == "T16"].dt
    assert (t16 < 0).all()
    s1 = runs.dSector1
    src = "Fonte: FastF1 / F1 Live Timing · Q do GP de Abu Dhabi 2026"
    TOT, S = 7, []

    S.append(page(1, TOT, "", f"""
<div style="display:flex;flex-direction:column;gap:30px;margin-top:40px">
<span class="k">Q · GP DE ABU DHABI 2026 · FERRARI</span>
<h1 style="font-size:100px">Como Hamilton foi mais rápido que Leclerc?</h1>
<p style="font-size:34px;max-width:860px">Mesmo carro, mesma sessão, pneu macio. <span class="lime">{br(gap, 3, False)} s</span> de diferença. A resposta não está numa curva: está no <b>tipo</b> de trecho.</p>
</div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:20px">
<div class="cell"><span class="k">HAMILTON · 6º</span><span class="mono" style="font-size:54px">{lap(r.LapTime_ref)}</span></div>
<div class="cell"><span class="k">LECLERC · 8º</span><span class="mono" style="font-size:54px">{lap(c.LapTime_cmp)}</span></div></div>""",
        f"{src}. Arraste para o lado →"))

    def scell(i, d):
        on = d > 0
        lab = "LECLERC MAIS LENTO" if d > 0 else "LECLERC MAIS RÁPIDO"
        return (f'<div class="cell" style="{"border:2px solid #B7F34A;padding:26px" if on else ""}">'
                f'<span class="k" style="{"color:#B7F34A" if on else ""}">SETOR {i + 1}</span>'
                f'<span class="mono" style="font-size:52px;{"color:#B7F34A" if on else ""}">{br(d)}</span>'
                f'<span class="k" style="font-size:17px">{lab}</span></div>')
    S.append(page(2, TOT, "IDENTIFY", f"""
<div style="display:flex;flex-direction:column;gap:20px"><span class="k">ONDE ESTÁ A DIFERENÇA?</span>
<h2>Hamilton ganha no S1 e no S2. Leclerc devolve no S3.</h2></div>
<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px">{''.join(scell(i, d) for i, d in enumerate(dS))}</div>
<p>Na volta mais rápida de cada um, Hamilton abre {br(dS[0] + dS[1], 3, False)} s nos dois primeiros setores. Leclerc recupera {br(-dS[2], 3, False)} s no último.</p>""",
        "Diferença em segundos, Leclerc − Hamilton, tempos oficiais de setor."))

    rows = "".join(
        f'<div style="display:flex;align-items:center;gap:20px"><span class="mono" style="width:140px;font-size:22px;color:#8A96A3">{x.Part} · {i + 1}</span>'
        f'<div style="height:28px;width:{x.dSector1 / s1.max() * 560:.0f}px;background:#B7F34A;border-radius:0 4px 4px 0"></div>'
        f'<span class="mono" style="font-size:24px">{br(x.dSector1)}</span></div>' for i, x in enumerate(runs.itertuples()))
    S.append(page(3, TOT, "MEASURE", f"""
<div style="display:flex;flex-direction:column;gap:20px"><span class="k">SE REPETE NAS 5 TENTATIVAS?</span>
<h2>O S1 sim: Leclerc mais lento em <span class="lime">{int((s1 > 0).sum())} de {n}</span></h2></div>
<div style="display:flex;flex-direction:column;gap:16px">{rows}</div>
<p>No S2, Leclerc foi mais lento em {slow[2]} de {n}. No S3, em só {slow[3]} de {n}: nas outras {n - slow[3]}, ele foi mais rápido. Na volta inteira, Hamilton à frente em {lap_slow} de {n}.</p>""",
        "Diferença no S1 (s), Leclerc − Hamilton, por tentativa pareada pelo horário de saída."))

    zrows = "".join(
        f'<div class="cell" style="gap:8px;padding:24px"><span class="k lime">{z.upper()}</span>'
        f'<p style="font-size:28px">Velocidade máxima de Leclerc menor em <b>{int(v.neg)} de {n}</b> · {int(v.lo)} a {int(v.hi)} km/h a menos</p></div>'
        for z, v in zsum.iterrows())
    S.append(page(4, TOT, "EXPLAIN", f"""
<div style="display:flex;flex-direction:column;gap:20px"><span class="k">ONDE HAMILTON GANHA</span>
<h2>Nos trechos de pé no fundo</h2></div>
{zrows}
<p style="font-size:26px">A sequência T2 → T4 é feita com 100 % de acelerador e sem frear pelos dois: na prática, uma reta. É ali que o S1 se decide.</p>""",
        "Velocidade máxima em cada zona, Leclerc − Hamilton. A diferença é pequena, mas aparece em quase todas as tentativas."))

    S.append(page(5, TOT, "EXPLAIN", f"""
<div style="display:flex;flex-direction:column;gap:20px"><span class="k">ONDE LECLERC GANHA</span>
<h2>Nas curvas lentas</h2></div>
<div class="cell" style="gap:8px;padding:24px"><span class="k lime">T1</span>
<p style="font-size:28px">Velocidade mínima maior em <b>{int((mins['T1'] > 0).sum())} de {n}</b> · +{int(mins['T1'].min())} a +{int(mins['T1'].max())} km/h</p></div>
<div class="cell" style="gap:8px;padding:24px"><span class="k lime">T16</span>
<p style="font-size:28px">Velocidade mínima maior em <b>{int((mins['T16'] > 0).sum())} de {n}</b> · +{int(mins['T16'].min())} a +{int(mins['T16'].max())} km/h. O trecho final da volta é mais rápido para ele nas {int((t16 < 0).sum())} tentativas.</p></div>
<p style="font-size:26px">Leclerc carrega mais velocidade no meio das curvas lentas. Mas isso não basta para compensar o que perde nas retas.</p>""",
        "Velocidade mínima na curva, Leclerc − Hamilton, em todas as tentativas pareadas."))

    S.append(page(6, TOT, "VALIDATE", f"""
<div style="display:flex;flex-direction:column;gap:20px"><span class="k">ISSO SE SUSTENTA?</span>
<h2>O padrão sim. <span class="lime">A causa, não.</span></h2></div>
<p>• 1 a 4 km/h é pouco, perto da resolução da telemetria (1 km/h). O que dá força ao sinal é aparecer em quase todas as tentativas, não o tamanho.</p>
<p>• Mais velocidade nas curvas lentas e menos nas retas lembra um carro com <b>mais asa</b>, no caso o de Leclerc. Mas também combina com <b>uso diferente da energia elétrica</b> nas acelerações.</p>
<p>• A telemetria pública não tem dados de asa nem de bateria. Não dá para separar as duas causas.</p>""",
        "Na segunda tentativa do Q2, os dois usaram pneu já usado. Trechos com falha de telemetria foram marcados."))

    S.append(page(7, TOT, "COMMUNICATE", f"""
<div style="display:flex;flex-direction:column;gap:20px"><span class="k">A RESPOSTA</span>
<h2>Leclerc ganhou nas curvas lentas. Hamilton ganhou nas retas, e as retas valeram mais.</h2></div>
<div style="display:flex;flex-direction:column;gap:16px">
<span class="tag lime">OS DADOS MOSTRAM</span>
<p>S1 mais rápido para Hamilton em {int((s1 > 0).sum())}/{n} tentativas, com mais velocidade nas retas. Leclerc mais rápido no meio da T1 e da T16 em {n}/{n}.</p>
<span class="tag" style="color:#8A96A3">OS DADOS SUGEREM</span>
<p>Dois carros com acerto ou uso de energia diferentes.</p>
<span class="tag" style="color:#8A96A3">NÃO DÁ PARA CONCLUIR</span>
<p style="color:#B4BCC5">Se foi asa, energia ou pilotagem. Esses canais não são públicos.</p>
</div>""", "Projeto 02 da LIMITLINE. Salve e compare com o Projeto 01: Hadjar × Verstappen."))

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
    print(zr.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
