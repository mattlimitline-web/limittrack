"""Dados de corrida e classificação da API Jolpica-F1 (antiga Ergast). Não exige login.

Usa ``fastf1.ergast.Ergast``, que aproveita o mesmo cache do projeto.

O que a Jolpica fornece
-----------------------
* Tempo de cada volta de cada piloto na corrida, mais a posição ao fim da volta.
* Pit stops: volta da parada e tempo total no pit lane.
* Classificação: tempos do Q1, do Q2 e do Q3.
* Resultados da corrida: grid, posição final e status.

O que ela NÃO fornece (e as consequências)
------------------------------------------
* **Bandeiras e Safety Car/VSC:** as voltas neutralizadas são *inferidas* pelo
  ritmo do pelotão inteiro (ver :func:`flag_neutralized_laps`). É uma
  aproximação, não um registro oficial.
* **Tipo de pneu:** os stints são separados pelos pit stops, mas não dá para
  saber o composto de cada um.
* **Setores e telemetria:** só vêm do F1 Live Timing, que exige login F1TV.
"""

from __future__ import annotations

import pandas as pd
from fastf1.ergast import Ergast

from .config import setup_cache

_PAGE = 100  # tamanho de página usado na API


def _client() -> Ergast:
    setup_cache()
    return Ergast(result_type="pandas", auto_cast=True, limit=_PAGE)


def _all_pages(fetch) -> pd.DataFrame:
    """Busca todas as páginas de uma consulta paginada e junta os resultados."""
    frames, offset = [], 0
    while True:
        resp = fetch(offset)
        if resp.content:
            frames.append(resp.content[0])
        offset += _PAGE
        if offset >= resp.total_results:
            break
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


# ---------------------------------------------------------------------------
# Download
# ---------------------------------------------------------------------------

def race_results(year: int, rnd: int) -> pd.DataFrame:
    """Resultado oficial da corrida (grid, posição final, status, pontos)."""
    df = _client().get_race_results(year, rnd).content[0]
    return df.rename(columns={"driverCode": "Driver"})


def qualifying_results(year: int, rnd: int) -> pd.DataFrame:
    """Q1, Q2 e Q3 de cada piloto, com ``BestQuali`` = melhor das três."""
    df = _client().get_qualifying_results(year, rnd).content[0].rename(columns={"driverCode": "Driver"})
    df["BestQuali"] = df[["Q1", "Q2", "Q3"]].min(axis=1)
    # Qual sessão deu a melhor volta. Pilotos eliminados no Q1 só têm a volta do
    # Q1, com a pista menos emborrachada, e isso distorce a comparação com a corrida.
    df["BestFrom"] = df[["Q1", "Q2", "Q3"]].idxmin(axis=1)
    return df[["position", "Driver", "constructorName", "Q1", "Q2", "Q3", "BestQuali", "BestFrom"]]


def pit_stops(year: int, rnd: int) -> pd.DataFrame:
    """Pit stops (volta, número da parada e tempo total no pit lane)."""
    e = _client()
    return _all_pages(lambda off: e.get_pit_stops(year, rnd, offset=off))


def race_laps(year: int, rnd: int) -> pd.DataFrame:
    """Uma linha por volta por piloto, já marcando paradas e stints.

    Colunas: ``Driver``, ``Team``, ``Lap``, ``Position``, ``LapTime``,
    ``Seconds``, ``Stint``, ``InLap``, ``OutLap``.
    """
    e = _client()
    laps = _all_pages(lambda off: e.get_lap_times(year, rnd, offset=off))
    res = race_results(year, rnd)[["driverId", "Driver", "constructorName"]]
    laps = laps.merge(res, on="driverId", how="left").rename(
        columns={"number": "Lap", "position": "Position", "time": "LapTime",
                 "constructorName": "Team"})
    laps["Seconds"] = laps["LapTime"].dt.total_seconds()

    stops = pit_stops(year, rnd)
    laps["InLap"] = False
    laps["OutLap"] = False
    if not stops.empty:
        key = set(zip(stops["driverId"], stops["lap"]))
        laps["InLap"] = [(d, l) in key for d, l in zip(laps["driverId"], laps["Lap"])]
        laps["OutLap"] = [(d, l - 1) in key for d, l in zip(laps["driverId"], laps["Lap"])]
    laps = laps.sort_values(["Driver", "Lap"]).reset_index(drop=True)
    laps["Stint"] = laps.groupby("Driver")["OutLap"].cumsum().astype(int) + 1
    return laps[["Driver", "Team", "Lap", "Position", "LapTime", "Seconds",
                 "Stint", "InLap", "OutLap"]]


# ---------------------------------------------------------------------------
# Limpeza
# ---------------------------------------------------------------------------

def flag_neutralized_laps(laps: pd.DataFrame, factor: float = 1.10) -> pd.Series:
    """**Infere** voltas com SC/VSC ou bandeira vermelha pelo ritmo do pelotão.

    Uma volta é marcada quando a mediana do pelotão naquela volta passa de
    ``factor`` × a mediana de todas as voltas da corrida. Isso é uma
    heurística: a Jolpica não informa bandeiras. Confira com o relato oficial
    da corrida antes de tirar conclusões.

    Returns:
        Série booleana com índice = número da volta.
    """
    per_lap = laps.groupby("Lap")["Seconds"].median()
    return per_lap > factor * laps["Seconds"].median()


def clean_race_laps(laps: pd.DataFrame, threshold: float = 1.07,
                    neutral_factor: float = 1.10) -> pd.DataFrame:
    """Voltas "representativas" de ritmo. Filtros, nesta ordem:

    1. remove a volta 1 (largada parada);
    2. remove a volta de entrada e a de saída dos boxes;
    3. remove as voltas que :func:`flag_neutralized_laps` infere como neutralizadas;
    4. remove as voltas acima de ``threshold`` × a volta mais rápida da corrida
       (o mesmo critério de 107 % do FastF1, que tira tráfego intenso, erros
       e problemas).
    """
    neutral = flag_neutralized_laps(laps, neutral_factor)
    neutral_laps = set(neutral[neutral].index)
    out = laps[(laps["Lap"] > 1) & ~laps["InLap"] & ~laps["OutLap"]
               & ~laps["Lap"].isin(neutral_laps)]
    return out[out["Seconds"] <= threshold * laps["Seconds"].min()].copy()
