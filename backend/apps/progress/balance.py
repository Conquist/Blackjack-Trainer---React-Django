"""Ganancias y pérdidas de la mesa desde la última recarga de saldo (pilar Progresar).

Se calcula al vuelo: cada recarga es un `BalanceTransaction` de tipo `reload` y cada ronda liquidada
guarda su resultado neto (`Round.net_result`). Cuentan las rondas cuya primera apuesta es posterior
a la última recarga (se comparan los ids de los movimientos, que van en orden): una ronda que ya
estaba en juego al recargar no cuenta. El saldo tras cada mano es el del último movimiento de la ronda.
"""

from decimal import Decimal

from django.db.models import Max, Min, Q
from django.utils import timezone

from apps.game.models import Round
from apps.users.models import BalanceTransaction


def _money(value: Decimal) -> str:
    return f"{value:.2f}"


def balance_series(user) -> dict:
    movements = BalanceTransaction.objects.filter(user=user)
    last_reload = movements.filter(kind=BalanceTransaction.Kind.RELOAD).order_by("id").last()
    if last_reload:
        start_balance = last_reload.balance_after
    else:
        first = movements.order_by("id").first()
        start_balance = first.balance_after - first.amount if first else user.virtual_balance

    rounds = (
        Round.objects.filter(session__user=user, status=Round.Status.SETTLED)
        .annotate(
            first_bet=Min("balance_transactions__id", filter=Q(balance_transactions__kind=BalanceTransaction.Kind.BET)),
            last_movement=Max("balance_transactions__id"),
        )
        .filter(first_bet__isnull=False)
        .order_by("first_bet")
    )
    if last_reload:
        rounds = rounds.filter(first_bet__gt=last_reload.id)
    rounds = list(rounds)
    balance_after = dict(
        movements.filter(id__in=[r.last_movement for r in rounds]).values_list("id", "balance_after")
    )

    cumulative = Decimal("0")
    points = []
    for r in rounds:
        cumulative += r.net_result
        points.append(
            {
                "round": r.id,
                "settled_at": timezone.localtime(r.settled_at).isoformat(),
                "net": _money(r.net_result),
                "cumulative": _money(cumulative),
                "balance": _money(balance_after[r.last_movement]),
            }
        )
    return {
        "since": timezone.localtime(last_reload.created_at).isoformat() if last_reload else None,
        "start_balance": _money(start_balance),
        "hands": len(points),
        "net": _money(cumulative),
        "points": points,
    }
