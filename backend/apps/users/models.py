from decimal import Decimal

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Usuario de la plataforma. Cada usuario tiene un saldo virtual (sin dinero real)."""

    virtual_balance = models.DecimalField(
        "saldo virtual", max_digits=12, decimal_places=2, default=Decimal("1000.00")
    )

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"
