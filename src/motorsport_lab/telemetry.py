"""Análises de telemetria de uma volta.

Cobre: velocidade ao longo da volta, pontos de frenagem, uso do acelerador,
uso das marchas, velocidade mínima nas curvas e ganho/perda de tempo por
distância e por curva.

O que é medido e o que é inferido
---------------------------------
Os canais do F1 Live Timing (via FastF1) são ``Speed`` (km/h), ``RPM``,
``nGear``, ``Throttle`` (0-100 %), ``Brake`` e ``DRS``. Alguns limites
importam para não tirar conclusões erradas:

* ``Brake`` é **binário** (pedal acionado ou não). Ele **não** mede a pressão
  de frenagem. Dá para ver *onde* o piloto começa a frear, mas não *com que
  força*.
* A amostragem dos dados do carro é de poucas amostras por segundo, não um
  sinal contínuo. Dá para medir com ``tel["Time"].diff().median()``. Em alta
  velocidade, o carro anda dezenas de metros entre uma amostra e outra, e
  isso limita a precisão do ponto exato de frenagem.
* ``Distance`` não é medida pelo carro. O FastF1 calcula esse canal
  integrando a velocidade no tempo, então pequenas diferenças se acumulam ao
  longo da volta.

Os números que saem destas funções são **dados observados e derivados**.
Explicações como "o carro tem mais downforce" ou "o piloto poupou pneu" são
**hipóteses** e devem ser apresentadas como tal.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TELEMETRY_COLUMNS = ["Distance", "Time", "Speed", "Throttle", "Brake", "nGear", "RPM", "DRS"]


# ---------------------------------------------------------------------------
# Preparação
# ---------------------------------------------------------------------------

def _frozen_speed_mask(tel: pd.DataFrame, min_repeat: int = 3, max_speed: float = 230.0) -> np.ndarray:
    """Marca amostras com velocidade "travada" (ver :func:`data_quality_flags`)."""
    mask = np.zeros(len(tel), dtype=bool)
    run = (tel["Speed"].diff() != 0).cumsum()
    for _, g in tel.groupby(run):
        implausible = g["nGear"].nunique() > 1 or g["Speed"].iloc[0] < max_speed
        if len(g) >= min_repeat and (g["Throttle"] > 95).all() and implausible:
            mask[g.index[1:]] = True          # a 1ª amostra do trecho é considerada válida
    return mask


def lap_telemetry(lap, repair_frozen_speed: bool = True) -> pd.DataFrame:
    """Telemetria do carro numa volta, ancorada no início e no fim oficial da volta.

    Etapas:

    1. Lê ``lap.get_car_data()``. São só os dados reais do carro, sem interpolação.
    2. Se ``repair_frozen_speed``: substitui a velocidade "travada" (mesmo valor
       repetido enquanto o carro sobe de marcha acelerando a fundo) por uma
       interpolação linear entre as amostras válidas vizinhas. Essas amostras
       ficam com ``Imputed = True``. **Elas são estimativas, não medições.**
    3. Calcula ``Distance`` integrando a velocidade (regra do trapézio).
    4. Acrescenta âncoras em ``Seconds = 0`` e em ``Seconds = LapTime``, com a
       distância extrapolada até a linha de chegada.
    5. Guarda os tempos oficiais do fim do S1 e do S2 em
       ``attrs["sector_end_seconds"]``, para o alinhamento em :func:`delta_time`.

    A posição X/Y também foi testada para medir a distância. Nos dados
    públicos ela foi **menos precisa** (erro de até ~0,18 s nos fins de setor,
    em 4 duplas do Q de Abu Dhabi 2026), então não é usada.
    """
    tel = lap.get_car_data()
    cols = [c for c in TELEMETRY_COLUMNS if c in tel.columns and c != "Distance"]
    out = pd.DataFrame(tel[cols]).reset_index(drop=True)
    out["Seconds"] = out["Time"].dt.total_seconds()
    for c in ("Speed", "Throttle", "RPM"):
        if c in out:
            out[c] = out[c].astype(float)
    out["Imputed"] = False
    if repair_frozen_speed:
        bad = _frozen_speed_mask(out)
        if bad.any():
            good = ~bad
            out.loc[bad, "Speed"] = np.interp(out.loc[bad, "Seconds"], out.loc[good, "Seconds"],
                                              out.loc[good, "Speed"])
            out["Imputed"] = bad

    lap_time = lap["LapTime"].total_seconds()
    v = out["Speed"].to_numpy() / 3.6
    t = out["Seconds"].to_numpy()
    dist = np.concatenate(([0.0], np.cumsum((v[1:] + v[:-1]) / 2 * np.diff(t))))
    dist += v[0] * t[0]                                     # trecho antes da 1ª amostra
    out["Distance"] = dist
    end_dist = dist[-1] + v[-1] * max(lap_time - t[-1], 0.0)

    start_row, end_row = out.iloc[0].copy(), out.iloc[-1].copy()
    start_row["Seconds"], start_row["Distance"] = 0.0, 0.0
    end_row["Seconds"], end_row["Distance"] = lap_time, end_dist
    out = pd.concat([start_row.to_frame().T, out, end_row.to_frame().T], ignore_index=True)
    out = out[out["Seconds"] <= lap_time].reset_index(drop=True)
    for c in ("Distance", "Seconds", "Speed", "Throttle", "RPM"):
        if c in out:
            out[c] = out[c].astype(float)
    out["Imputed"] = out["Imputed"].astype(bool)
    out["RelDistance"] = out["Distance"] / end_dist
    try:
        s1 = lap["Sector1Time"].total_seconds()
        s2 = s1 + lap["Sector2Time"].total_seconds()
        if np.isfinite(s1) and np.isfinite(s2):
            out.attrs["sector_end_seconds"] = [s1, s2]
    except (KeyError, AttributeError):
        pass
    return out


def resample_on_distance(tel: pd.DataFrame, step_m: float = 5.0,
                         max_distance: float | None = None) -> pd.DataFrame:
    """Reamostra a telemetria numa grade regular de distância.

    Dois pilotos não têm amostras nos mesmos pontos da pista. Para comparar
    os dois ponto a ponto, colocamos ambos na mesma grade de distância.

    * Canais contínuos (velocidade, tempo, acelerador, RPM): interpolação linear.
    * Canais discretos (marcha, freio, DRS): valor da amostra mais próxima,
      para não inventar valores intermediários como "marcha 4,5".
    """
    tel = tel.sort_values("Distance").drop_duplicates("Distance")
    end = tel["Distance"].max() if max_distance is None else max_distance
    grid = np.arange(0.0, end, step_m)
    d = tel["Distance"].to_numpy(dtype=float)
    out = {"Distance": grid}
    for col in ("Seconds", "Speed", "Throttle", "RPM"):
        if col in tel:
            out[col] = np.interp(grid, d, tel[col].to_numpy(dtype=float))
    nearest = np.clip(np.searchsorted(d, grid), 0, len(d) - 1)
    for col in ("nGear", "Brake", "DRS"):
        if col in tel:
            out[col] = tel[col].to_numpy()[nearest]
    return pd.DataFrame(out)


# ---------------------------------------------------------------------------
# Comparação entre duas voltas
# ---------------------------------------------------------------------------

def _sector_knots(tel: pd.DataFrame) -> np.ndarray:
    ends = tel.attrs["sector_end_seconds"]
    pos = np.interp(ends, tel["Seconds"].to_numpy(float), tel["Distance"].to_numpy(float))
    return np.array([0.0, *pos, float(tel["Distance"].max())])


def delta_time(ref: pd.DataFrame, comp: pd.DataFrame, step_m: float = 5.0) -> pd.DataFrame:
    """Diferença de tempo acumulada ao longo da volta (comp − ref).

    Delta positivo = ``comp`` está **atrás** de ``ref`` naquele ponto.
    Negativo = ``comp`` está à frente.

    Alinhamento
    -----------
    A distância integrada difere um pouco de piloto para piloto. Para que esse
    erro não se acumule, as voltas são alinhadas com âncoras oficiais:

    * início (0 s) e fim da volta (``LapTime``), sempre;
    * fim do S1 e do S2, quando os dois têm tempos de setor válidos.

    Entre as âncoras, a posição de ``comp`` é mapeada de forma linear para a
    escala de ``ref``. O delta é **exato nas âncoras** (bate com a
    cronometragem oficial). Entre elas, é uma estimativa feita pela telemetria.
    """
    use_sectors = "sector_end_seconds" in ref.attrs and "sector_end_seconds" in comp.attrs
    ref_len = float(ref["Distance"].max())
    if use_sectors:
        ref_knots = _sector_knots(ref)
        comp_knots = _sector_knots(comp)
        ref_pos = ref["Distance"].to_numpy(float)
        comp_pos = np.interp(comp["Distance"].to_numpy(float), comp_knots, ref_knots)
    else:
        ref_knots = np.array([0.0, ref_len])
        ref_pos = ref["RelDistance"].to_numpy(float) * ref_len
        comp_pos = comp["RelDistance"].to_numpy(float) * ref_len
    grid = np.append(np.arange(0.0, ref_len, step_m), ref_len)

    def on_grid(pos, values):
        order = np.argsort(pos, kind="stable")
        pos, values = pos[order], np.asarray(values, float)[order]
        keep = np.concatenate(([True], np.diff(pos) > 0))
        return np.interp(grid, pos[keep], values[keep])

    out = pd.DataFrame({
        "Distance": grid,
        "SpeedRef": on_grid(ref_pos, ref["Speed"]),
        "SpeedComp": on_grid(comp_pos, comp["Speed"]),
        "Delta": on_grid(comp_pos, comp["Seconds"]) - on_grid(ref_pos, ref["Seconds"]),
    })
    out.attrs["anchors_m"] = list(ref_knots)
    return out


# ---------------------------------------------------------------------------
# Frenagem, acelerador e marchas
# ---------------------------------------------------------------------------

def braking_zones(tel: pd.DataFrame, min_speed_drop: float = 20.0) -> pd.DataFrame:
    """Detecta as zonas de frenagem (trechos contínuos com ``Brake`` acionado).

    Args:
        min_speed_drop: queda mínima de velocidade (km/h) para a zona contar.
            Descarta toques leves no freio que não são frenagem de curva.

    Returns:
        Uma linha por zona: distância de início e fim, velocidades de entrada e
        mínima, e a queda de velocidade.
    """
    t = tel.sort_values("Distance").reset_index(drop=True)
    brake = t["Brake"].astype(bool).to_numpy()
    edges = np.diff(np.concatenate(([0], brake.astype(int), [0])))
    starts, ends = np.where(edges == 1)[0], np.where(edges == -1)[0] - 1
    rows = []
    for s, e in zip(starts, ends):
        seg = t.iloc[s:e + 1]
        v_in, v_min = float(seg["Speed"].iloc[0]), float(seg["Speed"].min())
        if v_in - v_min < min_speed_drop:
            continue
        rows.append({
            "BrakeStart_m": float(seg["Distance"].iloc[0]),
            "BrakeEnd_m": float(seg["Distance"].iloc[-1]),
            "EntrySpeed": v_in,
            "MinSpeed": v_min,
            "SpeedDrop": v_in - v_min,
            "Length_m": float(seg["Distance"].iloc[-1] - seg["Distance"].iloc[0]),
        })
    return pd.DataFrame(rows, columns=["BrakeStart_m", "BrakeEnd_m", "EntrySpeed",
                                       "MinSpeed", "SpeedDrop", "Length_m"])


def throttle_summary(tel: pd.DataFrame, full_threshold: float = 98.0) -> dict:
    """Resumo do uso do acelerador, ponderado pela distância percorrida.

    Retorna a fração da volta com acelerador cheio (``>= full_threshold``),
    a fração sem acelerador (0 %), a fração com acelerador parcial e a média.
    """
    r = resample_on_distance(tel, 1.0)
    thr = r["Throttle"]
    return {
        "full_throttle_pct": float((thr >= full_threshold).mean() * 100),
        "partial_throttle_pct": float(((thr > 0) & (thr < full_threshold)).mean() * 100),
        "no_throttle_pct": float((thr <= 0).mean() * 100),
        "mean_throttle": float(thr.mean()),
    }


def gear_usage(tel: pd.DataFrame) -> pd.DataFrame:
    """Porcentagem da distância da volta percorrida em cada marcha."""
    r = resample_on_distance(tel, 1.0)
    pct = r["nGear"].value_counts(normalize=True).sort_index() * 100
    return pct.rename_axis("Gear").reset_index(name="DistancePct")


# ---------------------------------------------------------------------------
# Curvas
# ---------------------------------------------------------------------------

def corner_labels(corners: pd.DataFrame) -> list[str]:
    """Rótulos das curvas, como "T1" e "T10a"."""
    letters = corners.get("Letter", pd.Series([""] * len(corners))).fillna("").astype(str)
    return [f"T{int(n)}{l}" for n, l in zip(corners["Number"], letters)]


def corner_min_speeds(tel: pd.DataFrame, corners: pd.DataFrame,
                      window_m: float = 100.0) -> pd.DataFrame:
    """Velocidade mínima perto de cada curva.

    A janela de cada curva vai até ``window_m`` metros para cada lado, mas
    **para no ponto médio até a curva vizinha**. Assim, curvas próximas (por
    exemplo, T6 e T7) não pegam o mesmo ponto de mínima. Quando uma curva não
    tem mínimo local próprio (as duas fazem parte de uma mesma frenagem), elas
    podem mostrar valores parecidos.

    ``corners`` vem de ``session.get_circuit_info().corners``. A coluna
    ``Distance`` dá a posição de cada curva numa volta de referência do
    circuito. Pequenas diferenças para a distância desta volta são esperadas.
    """
    c = corners.sort_values("Distance").reset_index(drop=True)
    d = c["Distance"].to_numpy(float)
    mids = (d[:-1] + d[1:]) / 2
    lo = np.concatenate(([-np.inf], mids))
    hi = np.concatenate((mids, [np.inf]))
    rows = []
    for label, dist, a, b in zip(corner_labels(c), d, lo, hi):
        a, b = max(a, dist - window_m), min(b, dist + window_m)
        seg = tel[(tel["Distance"] >= a) & (tel["Distance"] <= b)]
        if seg.empty:
            continue
        i = seg["Speed"].idxmin()
        rows.append({"Corner": label, "CornerDistance": float(dist),
                     "MinSpeed": float(seg.loc[i, "Speed"]),
                     "MinSpeedAt_m": float(seg.loc[i, "Distance"]),
                     "GearAtMin": seg.loc[i, "nGear"] if "nGear" in seg else np.nan})
    return pd.DataFrame(rows)


def time_delta_by_corner(delta: pd.DataFrame, corners: pd.DataFrame,
                         align_error_m: float = 10.0) -> pd.DataFrame:
    """Ganho ou perda de tempo em cada trecho da pista associado a uma curva.

    A pista é dividida em trechos cujos limites são os pontos médios entre
    curvas consecutivas. Cada trecho recebe o nome da curva que contém, e
    inclui a frenagem, o ápice e a saída. O trecho final ("Finish") é somado
    à última curva.

    ``SegmentDelta`` > 0 quer dizer que o piloto comparado **perdeu** tempo no
    trecho.

    Incerteza
    ---------
    O alinhamento entre as duas voltas tem um erro típico de ``align_error_m``
    metros. Esse valor vem da variação do comprimento integrado dos setores
    entre pilotos, observada no Q de Abu Dhabi 2026. Um erro de posição custa
    mais tempo onde o carro está lento, então::

        Uncertainty_s ≈ 2 × align_error_m / velocidade mínima no trecho (m/s)

    (o fator 2 é porque o erro afeta as duas pontas do trecho).
    ``Reliable`` = |SegmentDelta| > Uncertainty_s.
    """
    c = corners.sort_values("Distance").reset_index(drop=True)
    labels = corner_labels(c)
    dists = c["Distance"].to_numpy(dtype=float)
    mids = (dists[:-1] + dists[1:]) / 2
    total = float(delta["Distance"].max())
    first_lo = dists[0] - (mids[0] - dists[0]) if len(mids) else dists[0]
    bounds = np.concatenate(([0.0], [max(first_lo, 0.0)], mids, [total]))
    names = ["Start"] + labels
    d, dt = delta["Distance"].to_numpy(), delta["Delta"].to_numpy()
    v = np.minimum(delta["SpeedRef"].to_numpy(), delta["SpeedComp"].to_numpy()) / 3.6
    rows = []
    for name, lo, hi in zip(names, bounds[:-1], bounds[1:]):
        if hi <= lo:
            continue
        m = (d >= lo) & (d <= hi)
        unc = 2 * align_error_m / max(float(v[m].min()), 1.0)
        seg = float(np.interp(hi, d, dt) - np.interp(lo, d, dt))
        rows.append({"Segment": name, "From_m": lo, "To_m": hi, "SegmentDelta": seg,
                     "Uncertainty_s": unc, "Reliable": abs(seg) > unc})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Qualidade dos dados
# ---------------------------------------------------------------------------

def data_quality_flags(tel: pd.DataFrame, min_repeat: int = 3, max_gap_s: float = 0.6) -> pd.DataFrame:
    """Aponta trechos da telemetria com dados pouco confiáveis.

    * **Velocidade travada (imputada):** amostras que :func:`lap_telemetry`
      substituiu por interpolação (``Imputed``). O critério é ``min_repeat`` ou
      mais amostras com a mesma velocidade, acelerador acima de 95 % **e**
      troca de marcha para cima no meio do trecho (ou velocidade abaixo de
      230 km/h). Velocidade constante na velocidade máxima de uma reta é
      normal e não é marcada.
    * **Intervalo longo:** mais de ``max_gap_s`` segundos sem amostra.

    Esses trechos não devem ser usados para conclusões finas.
    """
    t = tel.iloc[1:-1].reset_index(drop=True)      # sem as âncoras
    rows = []
    if "Imputed" in t:
        run = (t["Imputed"] != t["Imputed"].shift()).cumsum()
        for _, g in t[t["Imputed"]].groupby(run[t["Imputed"]]):
            i0 = max(g.index[0] - 1, 0)
            rows.append({"Issue": "velocidade travada (imputada)", "From_m": t["Distance"].iloc[i0],
                         "To_m": g["Distance"].iloc[-1], "Samples": len(g) + 1,
                         "Detail": "velocidade substituída por interpolação"})
    gaps = t["Seconds"].diff()
    for i in np.where(gaps > max_gap_s)[0]:
        rows.append({"Issue": "intervalo longo", "From_m": t["Distance"].iloc[i - 1],
                     "To_m": t["Distance"].iloc[i], "Samples": 2,
                     "Detail": f"{gaps.iloc[i]:.2f} s sem amostra"})
    return pd.DataFrame(rows, columns=["Issue", "From_m", "To_m", "Samples", "Detail"])


# ---------------------------------------------------------------------------
# Fases de cada curva e alinhamento de distâncias
# ---------------------------------------------------------------------------

def to_reference_distance(tel: pd.DataFrame, ref: pd.DataFrame) -> np.ndarray:
    """Converte a distância de ``tel`` para a escala da volta de referência.

    Usa as mesmas âncoras oficiais de :func:`delta_time` (fim do S1, do S2 e
    da volta). Assim, um ponto de frenagem do piloto comparado pode ser posto
    lado a lado com o da referência.
    """
    d = tel["Distance"].to_numpy(float)
    if "sector_end_seconds" in tel.attrs and "sector_end_seconds" in ref.attrs:
        return np.interp(d, _sector_knots(tel), _sector_knots(ref))
    return d / d.max() * float(ref["Distance"].max())


def corner_phases(tel: pd.DataFrame, min_speed_drop: float = 20.0,
                  pickup_pct: float = 10.0, full_pct: float = 98.0,
                  distance: np.ndarray | None = None) -> pd.DataFrame:
    """Fases de cada curva com frenagem: frear → mínima → retomar → acelerar a fundo.

    Para cada zona de frenagem (segmentos de freio sem aceleração entre eles
    contam como uma zona só):

    * ``LiftOff_m``: primeira amostra com acelerador abaixo de ``full_pct``
      antes da frenagem (quando o piloto **tira o pé**). ``SpeedAtLift`` é a
      velocidade na última amostra com acelerador cheio;
    * ``BrakeStart_m``: primeira amostra com o freio acionado.
      ``EntrySpeed`` é a velocidade nesse momento;
    * ``MinSpeed`` / ``MinSpeed_m``: menor velocidade entre o início da frenagem
      e a retomada do acelerador;
    * ``Pickup_m``: primeira amostra, depois de soltar o freio, com acelerador
      >= ``pickup_pct``. É o momento em que o piloto **volta a acelerar**;
    * ``FullThrottle_m``: primeira amostra depois da retomada com acelerador
      >= ``full_pct``;
    * ``CoastBrakeToPickup_m``: distância entre o início da frenagem e a retomada.

    Args:
        distance: distâncias alternativas (por exemplo, na escala da volta de
            referência, vindas de :func:`to_reference_distance`). O padrão é
            ``tel["Distance"]``.

    Tolerância: as amostras chegam a cada ~0,24 s, então cada ponto tem
    incerteza de meio intervalo para cada lado (de ~10 m em curva lenta até
    ~20 m em alta velocidade).
    """
    t = tel.reset_index(drop=True).copy()
    if distance is not None:
        t["Distance"] = np.asarray(distance, float)
    brake = t["Brake"].astype(bool).to_numpy()
    thr = t["Throttle"].to_numpy(float)
    spd = t["Speed"].to_numpy(float)
    dist = t["Distance"].to_numpy(float)
    edges = np.diff(np.concatenate(([0], brake.astype(int), [0])))
    starts, ends = list(np.where(edges == 1)[0]), list(np.where(edges == -1)[0] - 1)
    # Junta segmentos de freio sem aceleração entre eles (ex.: soltar e voltar a
    # frear na mesma curva). Isso conta como uma única frenagem.
    merged = []
    for s_, e_ in zip(starts, ends):
        if merged and thr[merged[-1][1] + 1:s_].max(initial=0) < pickup_pct:
            merged[-1][1] = e_
        else:
            merged.append([s_, e_])
    rows = []
    for k, (s, e) in enumerate(merged):
        nxt = merged[k + 1][0] if k + 1 < len(merged) else len(t)
        after = np.arange(e + 1, nxt)
        pick = after[thr[after] >= pickup_pct]
        if len(pick) == 0:
            continue
        p = pick[0]
        full = after[(after >= p) & (thr[after] >= full_pct)]
        m = s + int(np.argmin(spd[s:p + 1]))
        lift = s
        while lift > 0 and thr[lift - 1] < full_pct:
            lift -= 1
        top = lift - 1 if lift > 0 else lift          # última amostra de acelerador cheio
        if spd[top] - spd[m] < min_speed_drop:
            continue
        rows.append({
            "LiftOff_m": dist[lift], "SpeedAtLift": spd[top],
            "BrakeStart_m": dist[s], "EntrySpeed": spd[s],
            "MinSpeed": spd[m], "MinSpeed_m": dist[m],
            "Pickup_m": dist[p], "FullThrottle_m": dist[full[0]] if len(full) else np.nan,
            "CoastBrakeToPickup_m": dist[p] - dist[s],
            "Imputed": bool(t["Imputed"].iloc[s:p + 1].any()) if "Imputed" in t else False,
        })
    return pd.DataFrame(rows)


def compare_corner_phases(ref_ph: pd.DataFrame, comp_ph: pd.DataFrame, corners: pd.DataFrame | None = None,
                          max_match_m: float = 80.0) -> pd.DataFrame:
    """Coloca lado a lado as fases das curvas dos dois pilotos.

    As zonas são casadas pelo ponto de velocidade mínima mais próximo (até
    ``max_match_m``). As distâncias de ``comp_ph`` já devem estar na escala da
    referência. As colunas ``*_diff`` são comp − ref: em metros, **positivo =
    o piloto comparado faz aquilo mais tarde**; em km/h, positivo = mais rápido.
    """
    rows = []
    for _, r in ref_ph.iterrows():
        gap = (comp_ph["MinSpeed_m"] - r["MinSpeed_m"]).abs()
        if gap.empty or gap.min() > max_match_m:
            continue
        c = comp_ph.loc[gap.idxmin()]
        row = {"Corner": "", "MinSpeed_m": r["MinSpeed_m"]}
        if corners is not None and len(corners):
            labels = corner_labels(corners)
            j = int(np.argmin(np.abs(corners["Distance"].to_numpy(float) - r["MinSpeed_m"])))
            row["Corner"] = labels[j]
        for col in ("LiftOff_m", "BrakeStart_m", "Pickup_m", "FullThrottle_m"):
            row[f"{col}_ref"], row[f"{col}_cmp"] = r[col], c[col]
            row[f"{col}_diff"] = c[col] - r[col]
        for col in ("SpeedAtLift", "EntrySpeed", "MinSpeed"):
            row[f"{col}_ref"], row[f"{col}_cmp"] = r[col], c[col]
            row[f"{col}_diff"] = c[col] - r[col]
        row["DataIssue"] = bool(r["Imputed"] or c["Imputed"])
        rows.append(row)
    return pd.DataFrame(rows)
