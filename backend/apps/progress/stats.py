"""Estadísticas de los ejercicios de Entrenar (pilar Progresar).

Se calculan al vuelo desde `TrainingSession` (cada sesión es una tanda) y `TrainingAttempt`: no se
guarda nada aparte. Las tandas sin intentos no cuentan.
"""

from decimal import ROUND_HALF_UP, Decimal

from django.db.models import Count, Q, Sum
from django.utils import timezone

from apps.training.models import TrainingMode, TrainingSession
from apps.training.speeds import SPEEDS_MS, nearest_speed

RECENT_SESSIONS = 10
# Velocidades del Running Count, de la más lenta a la más rápida. Cada tanda cuenta en la más cercana
# a su `speed_ms` (con 1,6 s, 1,2 s y 0,7 s: lenta desde 1400 ms, media de 950 a 1399 y rápida por debajo).
SPEEDS = tuple(SPEEDS_MS)


def _half_up(value: Decimal, step: str) -> Decimal:
    return value.quantize(Decimal(step), rounding=ROUND_HALF_UP)


def _stats(attempts: int, correct: int, total_ms: int) -> dict:
    """Aciertos en % con un decimal y tiempo medio al milisegundo (los medios se alejan del cero)."""
    if not attempts:
        return {"attempts": 0, "correct": 0, "accuracy": None, "avg_response_ms": None}
    return {
        "attempts": attempts,
        "correct": correct,
        "accuracy": float(_half_up(Decimal(correct * 100) / attempts, "0.1")),
        "avg_response_ms": int(_half_up(Decimal(total_ms) / attempts, "1")),
    }


def _totals(sessions) -> dict:
    return _stats(sum(s.n for s in sessions), sum(s.ok for s in sessions), sum(s.ms for s in sessions))


def _session(session) -> dict:
    entry = {
        "id": session.id,
        "started_at": timezone.localtime(session.started_at).isoformat(),
        **_stats(session.n, session.ok, session.ms),
    }
    if session.mode == TrainingMode.RUNNING_COUNT:
        speed_ms = session.settings["speed_ms"]
        entry |= {"speed": nearest_speed(speed_ms), "speed_ms": speed_ms}
    return entry


def _summary(mode: str, sessions: list) -> dict:
    summary = _totals(sessions)
    if mode == TrainingMode.RUNNING_COUNT:
        bands = {band: [] for band in SPEEDS}
        for s in sessions:
            bands[nearest_speed(s.settings["speed_ms"])].append(s)
        summary["by_speed"] = [{"speed": band, **_totals(bands[band])} for band in SPEEDS]
    summary["recent_sessions"] = [_session(s) for s in sessions[-RECENT_SESSIONS:]]
    return summary


def training_progress(user) -> dict:
    """Por ejercicio: totales, sus 10 últimas tandas (de la más antigua a la más reciente) y, en
    Running Count, los aciertos en cada velocidad."""
    sessions = (
        TrainingSession.objects.filter(user=user)
        .annotate(
            n=Count("attempts"),
            ok=Count("attempts", filter=Q(attempts__is_correct=True)),
            ms=Sum("attempts__response_ms"),
        )
        .filter(n__gt=0)
        .order_by("started_at", "id")
    )
    by_mode = {mode: [] for mode in TrainingMode.values}
    for s in sessions:
        by_mode[s.mode].append(s)
    return {mode: _summary(mode, mode_sessions) for mode, mode_sessions in by_mode.items()}
