from django.conf import settings
from django.db import models
from django.db.models import Q


class TrainingMode(models.TextChoices):
    RUNNING_COUNT = "running_count", "Running Count"
    TRUE_COUNT = "true_count", "True Count"
    BASIC_STRATEGY = "basic_strategy", "Estrategia básica"


class TrainingSession(models.Model):
    """Sesión de un ejercicio. `settings` guarda los ajustes elegidos (velocidad, cartas...)."""

    Mode = TrainingMode

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="training_sessions"
    )
    mode = models.CharField("modo", max_length=20, choices=TrainingMode.choices)
    settings = models.JSONField("ajustes", default=dict, blank=True)
    started_at = models.DateTimeField("inicio", auto_now_add=True, db_index=True)
    finished_at = models.DateTimeField("fin", null=True, blank=True)

    class Meta:
        verbose_name = "sesión de entrenamiento"
        verbose_name_plural = "sesiones de entrenamiento"
        ordering = ["-started_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(mode__in=TrainingMode.values), name="training_session_mode_valid"
            ),
        ]

    def __str__(self):
        return f"{self.get_mode_display()} de {self.user}"


class TrainingAttempt(models.Model):
    """Un intento dentro de una sesión: qué se preguntó, qué respondió y cuánto tardó."""

    session = models.ForeignKey(TrainingSession, on_delete=models.CASCADE, related_name="attempts")
    order = models.PositiveIntegerField("orden")
    prompt = models.JSONField("enunciado")
    expected_answer = models.CharField("respuesta correcta", max_length=40)
    user_answer = models.CharField("respuesta del usuario", max_length=40, blank=True)
    is_correct = models.BooleanField("acierto")
    response_ms = models.PositiveIntegerField("tiempo de respuesta (ms)")
    created_at = models.DateTimeField("fecha", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "intento"
        verbose_name_plural = "intentos"
        ordering = ["order"]
        constraints = [
            models.UniqueConstraint(
                fields=["session", "order"], name="training_attempt_session_order_unique"
            ),
            models.CheckConstraint(condition=Q(order__gte=1), name="training_attempt_order_positive"),
        ]

    def __str__(self):
        return f"Intento {self.order} ({'acierto' if self.is_correct else 'fallo'})"
