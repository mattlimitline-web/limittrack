"""Ritmo, consistência e classificação × corrida a partir de tabelas de tempos de volta.

As funções recebem DataFrames simples, com colunas ``Driver``, ``Lap``,
``Seconds`` e (opcional) ``Stint``. Assim servem tanto para os dados da
Jolpica quanto para os do FastF1 (depois de convertidos).
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def consistency_table(laps: pd.DataFrame, min_laps: int = 5) -> pd.DataFrame:
    """Métricas de dispersão dos tempos de volta, por piloto.

    * ``StdDev``: desvio padrão (s), sensível a voltas atípicas.
    * ``IQR``: intervalo interquartil (s), robusto a voltas atípicas. É o critério
      usado para ordenar a tabela.
    * ``CV_pct``: desvio / média × 100.

    Atenção: o tempo de volta também muda com combustível, desgaste de pneu e
    tráfego. Uma dispersão maior **não prova**, sozinha, que o piloto é menos
    consistente.
    """
    g = laps.groupby("Driver")["Seconds"]
    df = pd.DataFrame({
        "Laps": g.size(),
        "Median": g.median(),
        "Best": g.min(),
        "StdDev": g.std(),
        "IQR": g.quantile(.75) - g.quantile(.25),
    })
    df["CV_pct"] = df["StdDev"] / g.mean() * 100
    return df[df["Laps"] >= min_laps].sort_values("IQR")


def stint_trend(laps: pd.DataFrame, min_laps: int = 5) -> pd.DataFrame:
    """Evolução do tempo de volta dentro de cada stint (inclinação em s/volta).

    ``Trend_s_per_lap`` é a inclinação de uma reta (mínimos quadrados) do tempo
    de volta em função do número da volta, dentro do stint. Ela mede um efeito
    combinado: o combustível baixando deixa o carro mais rápido, e o desgaste
    do pneu deixa mais lento. Atribuir o valor a um desses efeitos é uma
    **hipótese**.
    """
    rows = []
    for (drv, stint), g in laps.groupby(["Driver", "Stint"]):
        if len(g) < min_laps:
            continue
        slope = np.polyfit(g["Lap"].to_numpy(float), g["Seconds"].to_numpy(float), 1)[0]
        rows.append({"Driver": drv, "Stint": int(stint), "FromLap": int(g["Lap"].min()),
                     "ToLap": int(g["Lap"].max()), "Laps": len(g),
                     "Median": g["Seconds"].median(), "Trend_s_per_lap": slope})
    return pd.DataFrame(rows)


def quali_vs_race(quali: pd.DataFrame, clean_laps: pd.DataFrame) -> pd.DataFrame:
    """Melhor volta da classificação × ritmo de corrida (mediana das voltas limpas).

    ``PaceDrop_s`` = mediana na corrida − melhor volta na classificação.
    ``PaceDrop_pct`` é a mesma diferença em %.

    Na corrida, o carro sai com mais combustível e o pneu se desgasta. Por isso
    a queda em si é **esperada**. A comparação útil é **entre pilotos**.

    Viés conhecido: quem foi eliminado no Q1 ou no Q2 só tem voltas de uma
    pista menos emborrachada e de menos tentativas. A melhor volta dessa pessoa
    tende a ser relativamente mais lenta, e a queda parece menor. A coluna
    ``BestFrom`` mostra de qual sessão veio a volta.
    """
    q = quali.set_index("Driver")["BestQuali"].dt.total_seconds().rename("QualiBest")
    if "BestFrom" in quali:
        q = pd.concat([q, quali.set_index("Driver")["BestFrom"]], axis=1)
    r = clean_laps.groupby("Driver")["Seconds"].agg(RaceMedian="median", RaceBest="min",
                                                   RaceCleanLaps="size")
    df = pd.concat([q, r], axis=1, join="inner")
    df["PaceDrop_s"] = df["RaceMedian"] - df["QualiBest"]
    df["PaceDrop_pct"] = df["PaceDrop_s"] / df["QualiBest"] * 100
    return df.sort_values("PaceDrop_s")
