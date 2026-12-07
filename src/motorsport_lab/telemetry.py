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

def lap_telemetry(lap) -> pd.DataFrame:
    """Extrai a telemetria do carro de uma volta, com distância e tempo em segundos.

    Args:
        lap: um ``fastf1.core.Lap`` (ex.: ``session.laps.pick_drivers("VER").pick_fastest()``).

    Returns:
        DataFrame com ``Distance`` (m), ``Seconds`` (s desde o início da volta)
        e os canais disponíveis.
    """
    tel = lap.get_car_data().add_distance()
    cols = [c for c in TELEMETRY_COLUMNS if c in tel.columns]
    out = pd.DataFrame(tel[cols]).reset_index(drop=True)
    out["Seconds"] = out["Time"].dt.total_seconds()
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

def delta_time(ref: pd.DataFrame, comp: pd.DataFrame, step_m: float = 5.0) -> pd.DataFrame:
    """Diferença de tempo acumulada ao longo da volta (comp − ref).

    Delta positivo = ``comp`` está **atrás** de ``ref`` naquele ponto.
    Negativo = ``comp`` está à frente.

    As duas voltas são cortadas na menor das distâncias totais, porque
    trajetórias diferentes geram distâncias integradas ligeiramente diferentes.
    """
    end = min(ref["Distance"].max(), comp["Distance"].max())
    r = resample_on_distance(ref, step_m, end)
    c = resample_on_distance(comp, step_m, end)
    return pd.DataFrame({
        "Distance": r["Distance"],
        "SpeedRef": r["Speed"],
        "SpeedComp": c["Speed"],
        "Delta": c["Seconds"] - r["Seconds"],
    })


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
    """Velocidade mínima numa janela de ±``window_m`` em volta de cada curva.

    ``corners`` vem de ``session.get_circuit_info().corners``, onde a coluna
    ``Distance`` dá a posição de cada curva na volta de referência do circuito.
    A janela compensa pequenas diferenças entre essa distância e a distância
    integrada da volta analisada.
    """
    rows = []
    for label, dist in zip(corner_labels(corners), corners["Distance"]):
        seg = tel[(tel["Distance"] >= dist - window_m) & (tel["Distance"] <= dist + window_m)]
        if seg.empty:
            continue
        i = seg["Speed"].idxmin()
        rows.append({"Corner": label, "CornerDistance": float(dist),
                     "MinSpeed": float(seg.loc[i, "Speed"]),
                     "MinSpeedAt_m": float(seg.loc[i, "Distance"]),
                     "GearAtMin": seg.loc[i, "nGear"] if "nGear" in seg else np.nan})
    return pd.DataFrame(rows)


def time_delta_by_corner(delta: pd.DataFrame, corners: pd.DataFrame) -> pd.DataFrame:
    """Ganho ou perda de tempo em cada trecho da pista associado a uma curva.

    A pista é dividida em trechos cujos limites são os pontos médios entre
    curvas consecutivas. Cada trecho recebe o nome da curva que contém, e
    inclui a frenagem, o ápice e a saída.

    ``SegmentDelta`` > 0 quer dizer que o piloto comparado **perdeu** tempo
    naquele trecho em relação à referência.

    O trecho antes da primeira curva e depois da última aparecem como
    "Start" e "Finish".
    """
    c = corners.sort_values("Distance").reset_index(drop=True)
    labels = corner_labels(c)
    dists = c["Distance"].to_numpy(dtype=float)
    mids = (dists[:-1] + dists[1:]) / 2
    total = float(delta["Distance"].max())
    bounds = np.concatenate(([0.0], [dists[0] - (mids[0] - dists[0]) if len(mids) else dists[0]],
                             mids, [min(total, dists[-1] + 150.0)], [total]))
    names = ["Start"] + labels + ["Finish"]
    d, dt = delta["Distance"].to_numpy(), delta["Delta"].to_numpy()
    rows = []
    for name, a, b in zip(names, bounds[:-1], bounds[1:]):
        if b <= a:
            continue
        da, db = np.interp(a, d, dt), np.interp(b, d, dt)
        rows.append({"Segment": name, "From_m": a, "To_m": b, "SegmentDelta": db - da})
    return pd.DataFrame(rows)
