"""Borrar todas las estadísticas del usuario (pilar Progresar).

Se borra lo que alimenta Progresar: las tandas de Entrenar con sus intentos, el historial de la mesa
(rondas con sus manos y decisiones, y las partidas ya terminadas) y los movimientos de saldo. Se quedan
la cuenta, el saldo actual y la partida abierta con sus reglas y su zapato. Con una ronda en juego no se
borra nada: su apuesta ya se ha cobrado y la ronda tiene que terminar.
"""

from django.contrib.auth import get_user_model
from django.db import transaction

from apps.game.models import GameSession, Round
from apps.game.services import GameConflict
from apps.training.models import TrainingSession
from apps.users.models import BalanceTransaction


def reset_stats(user) -> None:
    with transaction.atomic():
        get_user_model().objects.select_for_update().get(pk=user.pk)  # nada de jugadas a la vez
        rounds = Round.objects.filter(session__user=user)
        if rounds.filter(status=Round.Status.IN_PROGRESS).exists():
            raise GameConflict("Termina la ronda en juego antes de borrar tus estadísticas.")
        BalanceTransaction.objects.filter(user=user).delete()
        rounds.delete()
        GameSession.objects.filter(user=user, ended_at__isnull=False).delete()
        TrainingSession.objects.filter(user=user).delete()
