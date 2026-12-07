"""Testes dos cálculos de telemetria.

ATENÇÃO: estes testes usam telemetria **sintética**, criada à mão com
resultado conhecido. O objetivo é só verificar a matemática das funções.
Esses dados não representam nenhum carro, piloto ou circuito real.
"""

import numpy as np
import pandas as pd
import pytest

from motorsport_lab import telemetry as T


def synthetic_lap(speed_kmh: np.ndarray, length_m: float = 1000.0, n: int = 201) -> pd.DataFrame:
    """Volta sintética: velocidade dada sobre uma grade de distância."""
    d = np.linspace(0, length_m, n)
    v = np.interp(d, np.linspace(0, length_m, len(speed_kmh)), speed_kmh)
    dt = np.diff(d) / (v[:-1] / 3.6)
    secs = np.concatenate(([0.0], np.cumsum(dt)))
    return pd.DataFrame({"Distance": d, "RelDistance": d / length_m, "Seconds": secs, "Speed": v,
                         "Throttle": np.where(v > 150, 100.0, 40.0),
                         "Brake": np.zeros(n, dtype=bool), "nGear": np.where(v > 150, 8, 4)})


def test_delta_constant_speed():
    ref = synthetic_lap(np.array([180.0, 180.0]))   # 50 m/s
    comp = synthetic_lap(np.array([144.0, 144.0]))  # 40 m/s
    dl = T.delta_time(ref, comp, step_m=10)
    # Em 1000 m: ref = 20 s, comp = 25 s → delta = 5 s
    assert dl["Delta"].iloc[-1] == pytest.approx(1000 / 40 - 1000 / 50, rel=1e-6)
    assert (dl["Delta"].diff().dropna() >= 0).all()


def test_resample_keeps_discrete_values():
    lap = synthetic_lap(np.array([100.0, 200.0, 100.0]))
    r = T.resample_on_distance(lap, 7.0)
    assert set(r["nGear"].unique()) <= {4, 8}


def test_braking_zones_detection():
    lap = synthetic_lap(np.array([300.0, 300.0, 80.0, 250.0]))
    lap["Brake"] = (lap["Distance"] > 400) & (lap["Distance"] < 660)
    zones = T.braking_zones(lap)
    assert len(zones) == 1
    assert zones.iloc[0]["BrakeStart_m"] == pytest.approx(405, abs=5)
    assert zones.iloc[0]["SpeedDrop"] > 150


def test_braking_ignores_small_lifts():
    lap = synthetic_lap(np.array([200.0, 195.0, 200.0]))
    lap["Brake"] = (lap["Distance"] > 450) & (lap["Distance"] < 550)
    assert T.braking_zones(lap, min_speed_drop=20).empty


def test_gear_and_throttle_sum_to_100():
    lap = synthetic_lap(np.array([100.0, 250.0, 100.0]))
    assert T.gear_usage(lap)["DistancePct"].sum() == pytest.approx(100)
    s = T.throttle_summary(lap)
    assert s["full_throttle_pct"] + s["partial_throttle_pct"] + s["no_throttle_pct"] == pytest.approx(100)


def test_corner_min_speed_and_segments():
    lap = synthetic_lap(np.array([250.0, 90.0, 250.0, 120.0, 250.0]))
    corners = pd.DataFrame({"Number": [1, 2], "Letter": ["", ""], "Distance": [250.0, 750.0]})
    mins = T.corner_min_speeds(lap, corners)
    assert mins["Corner"].tolist() == ["T1", "T2"]
    assert mins.iloc[0]["MinSpeed"] == pytest.approx(90, abs=1)
    slow = lap.copy()
    slow["Speed"] = slow["Speed"] * 0.95
    slow["Seconds"] = slow["Seconds"] / 0.95
    dl = T.delta_time(lap, slow, 5)
    seg = T.time_delta_by_corner(dl, corners)
    # a soma dos trechos tem que ser igual ao delta total
    assert seg["SegmentDelta"].sum() == pytest.approx(dl["Delta"].iloc[-1], rel=1e-6)
    assert (seg["SegmentDelta"] > 0).all()


def test_delta_with_sector_anchors_matches_official():
    """Com âncoras de setor, o delta nas âncoras é igual aos tempos informados."""
    ref = synthetic_lap(np.array([180.0, 180.0]))
    comp = synthetic_lap(np.array([170.0, 190.0, 170.0]))
    # "tempos oficiais" acumulados: ref e comp nos mesmos pontos de 1/3 e 2/3 da volta
    for tel in (ref, comp):
        tel.attrs["sector_end_seconds"] = [float(np.interp(1000 / 3, tel["Distance"], tel["Seconds"])),
                                           float(np.interp(2000 / 3, tel["Distance"], tel["Seconds"]))]
    comp["Distance"] = comp["Distance"] * 0.99  # distância integrada um pouco diferente
    dl = T.delta_time(ref, comp, step_m=5)
    for a, (sr, sc) in zip(dl.attrs["anchors_m"][1:3], zip(ref.attrs["sector_end_seconds"],
                                                           comp.attrs["sector_end_seconds"])):
        assert np.interp(a, dl["Distance"], dl["Delta"]) == pytest.approx(sc - sr, abs=2e-3)


def test_corner_phases_and_merged_brake_segments():
    """Uma curva sintética: tira o pé, freia (com uma soltura breve), mínima, retoma."""
    n = 60
    d = np.linspace(0, 590, n)
    speed = np.interp(d, [0, 200, 300, 400, 590], [300, 300, 100, 100, 250])
    thr = np.where(d < 195, 100.0, 0.0)
    thr[(d >= 400) & (d < 450)] = 30.0
    thr[d >= 450] = 100.0
    brake = (d >= 200) & (d < 320)
    brake[(d >= 250) & (d < 260)] = False        # soltura breve, sem acelerar
    tel = pd.DataFrame({"Distance": d, "Speed": speed, "Throttle": thr, "Brake": brake,
                        "Seconds": d / 50, "Imputed": False})
    ph = T.corner_phases(tel)
    assert len(ph) == 1                                   # os dois segmentos viram uma zona
    row = ph.iloc[0]
    assert row["BrakeStart_m"] == pytest.approx(200, abs=10)
    assert row["Pickup_m"] == pytest.approx(400, abs=10)
    assert row["FullThrottle_m"] == pytest.approx(450, abs=10)
    assert row["MinSpeed"] == pytest.approx(100, abs=1)
