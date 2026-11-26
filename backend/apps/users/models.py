from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower


class ExperienceLevel(models.TextChoices):
    NONE = "none", "Nada"
    BASIC = "basic", "Sé jugar"
    COUNTER = "counter", "Ya cuento"


class TransactionKind(models.TextChoices):
    INITIAL = "initial", "Saldo inicial"
    BET = "bet", "Apuesta"
    PAYOUT = "payout", "Pago"
    RELOAD = "reload", "Recarga"


class User(AbstractUser):
    """Usuario de la plataforma. Cada usuario tiene un saldo virtual (sin dinero real)."""

    ExperienceLevel = ExperienceLevel

    virtual_balance = models.DecimalField(
        "saldo virtual", max_digits=12, decimal_places=2, default=Decimal("1000.00")
    )
    experience_level = models.CharField(
        "nivel de experiencia",
        max_length=10,
        choices=ExperienceLevel.choices,
        default=ExperienceLevel.BASIC,
    )

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"
        constraints = [
            models.CheckConstraint(
                condition=Q(virtual_balance__gte=0), name="users_user_balance_non_negative"
            ),
            models.CheckConstraint(
                condition=Q(experience_level__in=ExperienceLevel.values),
                name="users_user_experience_level_valid",
            ),
            # Email único sin distinguir mayúsculas. Se permite vacío (p. ej. superusuarios
            # creados a mano); el registro exigirá email.
            models.UniqueConstraint(
                Lower("email"),
                condition=~Q(email=""),
                name="users_user_email_ci_unique",
            ),
        ]


class BalanceTransaction(models.Model):
    """Movimiento del saldo virtual. `amount` es positivo al entrar fichas y negativo al salir."""

    Kind = TransactionKind

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="balance_transactions"
    )
    kind = models.CharField("tipo", max_length=10, choices=TransactionKind.choices)
    amount = models.DecimalField("importe", max_digits=12, decimal_places=2)
    balance_after = models.DecimalField("saldo resultante", max_digits=12, decimal_places=2)
    round = models.ForeignKey(
        "game.Round",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="balance_transactions",
    )
    created_at = models.DateTimeField("fecha", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "movimiento de saldo"
        verbose_name_plural = "movimientos de saldo"
        ordering = ["created_at", "id"]
        constraints = [
            models.CheckConstraint(
                condition=~Q(amount=0), name="users_balancetx_amount_non_zero"
            ),
            models.CheckConstraint(
                condition=Q(balance_after__gte=0), name="users_balancetx_balance_after_non_negative"
            ),
            models.CheckConstraint(
                condition=Q(kind__in=TransactionKind.values),
                name="users_balancetx_kind_valid",
            ),
        ]

    def __str__(self):
        return f"{self.get_kind_display()} {self.amount} ({self.user})"
