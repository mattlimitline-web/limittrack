"""Verificação rápida do ambiente do projeto (não precisa de login F1TV).

Uso:
    python scripts/check_environment.py [ANO]

O script confere:
1. as versões das bibliotecas;
2. o cache em ``data/cache``;
3. o calendário da temporada, que é público, e quais sessões já devem ter
   dados publicados;
4. o estado do login F1TV, só lendo o token local (sem pedir senha).
"""

from __future__ import annotations

import subprocess
import sys
from datetime import datetime, timezone

import fastf1
import matplotlib
import numpy as np
import pandas as pd
import plotly

from motorsport_lab.config import setup_cache
from motorsport_lab.data import get_schedule


def main(year: int) -> None:
    print("== Versões ==")
    print(f"Python {sys.version.split()[0]} | fastf1 {fastf1.__version__} | pandas {pd.__version__} | "
          f"numpy {np.__version__} | matplotlib {matplotlib.__version__} | plotly {plotly.__version__}")

    print("\n== Cache ==")
    print(setup_cache())

    print(f"\n== Calendário {year} ==")
    sched = get_schedule(year)
    now = pd.Timestamp(datetime.now(timezone.utc)).tz_localize(None)
    done = sched[sched["Session5DateUtc"] < now]
    print(f"{len(sched)} etapas no calendário; {len(done)} já terminaram (data da última sessão < agora).")
    cols = ["RoundNumber", "EventName", "Country", "EventFormat", "Session5DateUtc"]
    print(sched[cols].to_string(index=False))

    print("\n== Login F1TV (status) ==")
    subprocess.run([sys.executable, "-m", "fastf1", "auth", "f1tv", "--status"], check=False)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else datetime.now().year)
