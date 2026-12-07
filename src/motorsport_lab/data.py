"""Carregamento de sessões e verificação de disponibilidade dos dados.

Fontes de dados (pelo FastF1)
-----------------------------
* **Calendário:** fica disponível sem login.
* **Resultados e classificação:** vêm da API Jolpica-F1 (a antiga Ergast).
* **Tempos de volta, setores, telemetria e posição:** vêm do F1 Live Timing.
  Desde o FastF1 3.9, esses dados **exigem uma assinatura F1TV Access ou
  superior**. O FastF1 pede o login automaticamente quando precisa.

Quando os dados saem
--------------------
Os dados de uma sessão só são publicados depois que ela termina, e o atraso
varia. Este projeto usa uma margem conservadora própria (duração estimada da
sessão + 2 h). **Essa margem não é um número oficial.** Por isso
:func:`session_status` compara a data da sessão com o horário atual antes de
tentar baixar qualquer coisa.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import fastf1
import pandas as pd
from fastf1.exceptions import DataNotLoadedError

from .config import setup_cache

# Margem conservadora definida pelo projeto (não oficial), após o fim estimado.
PUBLICATION_MARGIN = timedelta(hours=2)

# Duração aproximada usada só para estimar quando a sessão termina.
_APPROX_DURATION = {
    "Race": timedelta(hours=2),
    "Sprint": timedelta(hours=1),
}
_DEFAULT_DURATION = timedelta(hours=1, minutes=30)


@dataclass(frozen=True)
class SessionStatus:
    """Situação de uma sessão em relação à publicação dos dados."""

    year: int
    event: str
    session: str
    start_utc: pd.Timestamp | None
    expected_available_utc: pd.Timestamp | None
    likely_available: bool

    def __str__(self) -> str:
        if self.start_utc is None:
            return f"{self.year} {self.event} {self.session}: sem data no calendário"
        state = "provavelmente disponível" if self.likely_available else "ainda não disponível"
        return (f"{self.year} {self.event} – {self.session}: início "
                f"{self.start_utc:%Y-%m-%d %H:%M} UTC → {state}")


def get_schedule(year: int, include_testing: bool = False) -> pd.DataFrame:
    """Retorna o calendário oficial da temporada (não exige login)."""
    setup_cache()
    return fastf1.get_event_schedule(year, include_testing=include_testing)


def session_status(year: int, event: str | int, session: str,
                   now: datetime | None = None) -> SessionStatus:
    """Estima se os dados de uma sessão já devem estar publicados.

    É uma **estimativa** feita só com o calendário. Ela não garante que os
    dados existam: sessões canceladas ou interrompidas podem ter dados
    incompletos.
    """
    setup_cache()
    now = now or datetime.now(timezone.utc)
    ev = fastf1.get_event(year, event)
    ses = ev.get_session(session)
    try:
        start_utc = pd.Timestamp(ev.get_session_date(session, utc=True))
    except Exception:  # calendário sem horário UTC
        start_utc = None
    if start_utc is None or pd.isna(start_utc):
        return SessionStatus(year, ev["EventName"], ses.name, None, None, False)
    if start_utc.tzinfo is None:
        start_utc = start_utc.tz_localize("UTC")
    duration = _APPROX_DURATION.get(ses.name, _DEFAULT_DURATION)
    available_at = start_utc + duration + PUBLICATION_MARGIN
    return SessionStatus(
        year=year,
        event=ev["EventName"],
        session=ses.name,
        start_utc=start_utc,
        expected_available_utc=available_at,
        likely_available=pd.Timestamp(now) >= available_at,
    )


def load_session(year: int, event: str | int, session: str, *,
                 laps: bool = True, telemetry: bool = True,
                 weather: bool = False, messages: bool = False,
                 check_availability: bool = True) -> fastf1.core.Session:
    """Carrega uma sessão com o cache ativado.

    Args:
        year: temporada (ex.: 2025).
        event: nome do GP (ex.: ``"Monza"``) ou número da etapa.
        session: ``"Q"``, ``"R"``, ``"S"``, ``"SQ"``, ``"FP1"`` etc.
        laps, telemetry, weather, messages: quais dados carregar. Carregar
            menos economiza tempo e download.
        check_availability: se ``True``, gera um erro claro quando a sessão
            ainda não aconteceu ou os dados ainda não devem ter saído.

    Raises:
        RuntimeError: se a sessão ainda não deve ter dados publicados.
        fastf1.exceptions.F1AuthError: se o login F1TV falhar.
    """
    setup_cache()
    if check_availability:
        status = session_status(year, event, session)
        if not status.likely_available:
            raise RuntimeError(
                f"{status}. Previsão de publicação: "
                f"{status.expected_available_utc} (estimativa)."
            )
    ses = fastf1.get_session(year, event, session)
    ses.load(laps=laps, telemetry=telemetry, weather=weather, messages=messages)
    if laps:
        # Sem login F1TV, o FastF1 só emite avisos e segue em frente, e o erro
        # aparece depois, ao acessar ``session.laps``. Aqui a falha é antecipada.
        try:
            n = len(ses.laps)
        except DataNotLoadedError:
            n = 0
        if n == 0:
            raise RuntimeError(
                "Os tempos de volta não foram carregados. A causa mais comum é a "
                "falta de login F1TV (exigido pelo FastF1 desde a versão 3.9).\n"
                + auth_status_hint()
            )
    return ses


def auth_status_hint() -> str:
    """Explica como conferir e fazer o login F1TV (texto informativo)."""
    return (
        "Para conferir o login F1TV:  python -m fastf1 auth f1tv --status\n"
        "Para fazer o login:          python -m fastf1 auth f1tv --authenticate "
        "--method browser\n"
        "O token fica fora do projeto (pasta de dados do usuário) e vale "
        "cerca de 4 dias."
    )
