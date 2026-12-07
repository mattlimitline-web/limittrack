"""Testes da limpeza de voltas e das métricas de ritmo.

ATENÇÃO: os dados aqui são **sintéticos**, criados só para validar a lógica.
"""

import pandas as pd
import pytest

from motorsport_lab import jolpica as J, pace


def synthetic_race() -> pd.DataFrame:
    rows = []
    for drv, base in (("AAA", 90.0), ("BBB", 91.0)):
        for lap in range(1, 21):
            s = base + 0.05 * lap
            if lap == 1:
                s += 8          # largada
            if lap == 10:
                s += 25         # neutralização simulada para todo o pelotão
            rows.append({"Driver": drv, "Lap": lap, "Seconds": s, "Stint": 1 if lap <= 12 else 2,
                         "InLap": lap == 12, "OutLap": lap == 13})
    return pd.DataFrame(rows)


def test_neutralized_lap_detected():
    neu = J.flag_neutralized_laps(synthetic_race())
    assert list(neu[neu].index) == [10]


def test_clean_laps_filters():
    cl = J.clean_race_laps(synthetic_race())
    assert not cl["Lap"].isin([1, 10, 12, 13]).any()
    assert len(cl) == 2 * 16


def test_stint_trend_slope():
    t = pace.stint_trend(J.clean_race_laps(synthetic_race()))
    assert t["Trend_s_per_lap"].tolist() == pytest.approx([0.05] * 4)


def test_quali_vs_race():
    q = pd.DataFrame({"Driver": ["AAA", "BBB"], "BestQuali": pd.to_timedelta([85.0, 86.0], unit="s"),
                      "BestFrom": ["Q3", "Q1"]})
    out = pace.quali_vs_race(q, J.clean_race_laps(synthetic_race()))
    assert out.loc["AAA", "PaceDrop_s"] == pytest.approx(out.loc["AAA", "RaceMedian"] - 85.0)
    assert out.loc["BBB", "BestFrom"] == "Q1"
