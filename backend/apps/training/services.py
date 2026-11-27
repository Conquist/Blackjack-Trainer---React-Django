"""Sesiones e intentos de entrenamiento en la base de datos."""

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from .models import TrainingAttempt, TrainingSession


@transaction.atomic
def start_session(user, mode: str, settings: dict) -> TrainingSession:
    """Empieza una sesión y cierra la que el usuario tuviera abierta."""
    TrainingSession.objects.filter(user=user, finished_at__isnull=True).update(finished_at=timezone.now())
    return TrainingSession.objects.create(user=user, mode=mode, settings=settings)


@transaction.atomic
def add_attempt(session: TrainingSession, graded: dict) -> TrainingAttempt:
    """Guarda un intento ya corregido (`AttemptSerializer`) con el siguiente número de la sesión."""
    TrainingSession.objects.select_for_update().filter(pk=session.pk).first()
    last = session.attempts.aggregate(n=Max("order"))["n"] or 0
    return TrainingAttempt.objects.create(session=session, order=last + 1, **graded)
