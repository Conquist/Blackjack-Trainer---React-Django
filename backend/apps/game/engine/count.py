"""Conteo Hi-Lo: +1 del 2 al 6, 0 del 7 al 9 y −1 los dieces y los ases."""

from decimal import ROUND_HALF_UP, Decimal

from .cards import rank_of


def hilo_value(code: str) -> int:
    rank = rank_of(code)
    if rank in ("2", "3", "4", "5", "6"):
        return 1
    if rank in ("7", "8", "9"):
        return 0
    return -1


def running_count(cards) -> int:
    return sum(hilo_value(c) for c in cards)


def seen_running_count(remaining, hidden=()) -> int:
    """Running count de las cartas vistas de un zapato del que quedan `remaining`.

    Un zapato completo suma 0, así que lo visto vale lo contrario de lo que queda por ver
    (lo que queda en el zapato más las cartas repartidas boca abajo, `hidden`).
    """
    return -(running_count(remaining) + running_count(hidden))


def _one_decimal(x: Decimal) -> float:
    return float(x.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def decks_remaining(unseen: int) -> float:
    return _one_decimal(Decimal(unseen) / 52)


def true_count(running: int, unseen: int) -> float:
    """Running count entre las barajas por ver, con un decimal (la mitad se aleja de cero)."""
    if unseen <= 0:
        return 0.0
    return _one_decimal(Decimal(running) * 52 / Decimal(unseen))
