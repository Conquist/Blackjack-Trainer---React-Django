"""Partidas de la mesa: sesión con sus reglas, rondas, manos y decisiones del jugador.

Las cartas se guardan como listas JSON de códigos (p. ej. ["AS", "10H"]); su formato lo
fija el motor de juego en la fase 4.
"""

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import F, Q

from .rules import DEFAULT_RULES, SURRENDER_LABELS, SURRENDER_MODES

BLACKJACK_PAYOUTS = ["3:2", "6:5"]


class RoundStatus(models.TextChoices):
    IN_PROGRESS = "in_progress", "En juego"
    SETTLED = "settled", "Liquidada"


class HandOutcome(models.TextChoices):
    PENDING = "pending", "Pendiente"
    WIN = "win", "Gana"
    LOSE = "lose", "Pierde"
    PUSH = "push", "Empate"
    BLACKJACK = "blackjack", "Blackjack"
    SURRENDER = "surrender", "Rendida"
    BUST = "bust", "Se pasa"


class Action(models.TextChoices):
    HIT = "hit", "Pedir"
    STAND = "stand", "Plantarse"
    DOUBLE = "double", "Doblar"
    SPLIT = "split", "Dividir"
    SURRENDER = "surrender", "Rendirse"


class GameSession(models.Model):
    """Sesión en la mesa. Copia las reglas al empezar: la jugada correcta depende de ellas."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="game_sessions"
    )
    decks = models.PositiveSmallIntegerField("barajas", default=DEFAULT_RULES.decks)
    dealer_hits_soft_17 = models.BooleanField(
        "la banca pide con soft 17", default=DEFAULT_RULES.dealer_hits_soft_17
    )
    blackjack_payout = models.CharField(
        "pago del blackjack",
        max_length=3,
        choices=[(p, p) for p in BLACKJACK_PAYOUTS],
        default=DEFAULT_RULES.blackjack_payout,
    )
    double_after_split = models.BooleanField(
        "doblar tras dividir", default=DEFAULT_RULES.double_after_split
    )
    surrender = models.CharField(
        "rendición",
        max_length=5,
        choices=list(SURRENDER_LABELS.items()),
        default=DEFAULT_RULES.surrender,
    )
    insurance = models.BooleanField("seguro", default=DEFAULT_RULES.insurance)
    max_splits = models.PositiveSmallIntegerField(
        "máximo de divisiones", default=DEFAULT_RULES.max_splits
    )
    penetration = models.FloatField("penetración", default=DEFAULT_RULES.penetration)
    min_bet = models.PositiveIntegerField("apuesta mínima", default=DEFAULT_RULES.min_bet)
    max_bet = models.PositiveIntegerField("apuesta máxima", default=DEFAULT_RULES.max_bet)
    shoe = models.JSONField("zapato (cartas restantes)", default=list, blank=True)
    started_at = models.DateTimeField("inicio", auto_now_add=True)
    ended_at = models.DateTimeField("fin", null=True, blank=True)

    class Meta:
        verbose_name = "partida"
        verbose_name_plural = "partidas"
        ordering = ["-started_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(decks__gte=1, decks__lte=8), name="game_session_decks_range"
            ),
            models.CheckConstraint(
                condition=Q(penetration__gte=0.5, penetration__lte=0.9),
                name="game_session_penetration_range",
            ),
            models.CheckConstraint(
                condition=Q(blackjack_payout__in=BLACKJACK_PAYOUTS),
                name="game_session_payout_valid",
            ),
            models.CheckConstraint(
                condition=Q(max_splits__lte=4), name="game_session_max_splits_range"
            ),
            models.CheckConstraint(
                condition=Q(surrender__in=SURRENDER_MODES), name="game_session_surrender_valid"
            ),
            models.CheckConstraint(condition=Q(min_bet__gte=1), name="game_session_min_bet_positive"),
            models.CheckConstraint(
                condition=Q(max_bet__gte=F("min_bet")), name="game_session_max_bet_gte_min"
            ),
        ]

    def __str__(self):
        return f"Partida {self.pk} de {self.user}"


class Round(models.Model):
    """Ronda dentro de una partida: una o varias manos del jugador contra la banca."""

    Status = RoundStatus

    session = models.ForeignKey(GameSession, on_delete=models.CASCADE, related_name="rounds")
    number = models.PositiveIntegerField("número")
    status = models.CharField(
        "estado", max_length=12, choices=RoundStatus.choices, default=RoundStatus.IN_PROGRESS
    )
    dealer_cards = models.JSONField("cartas de la banca", default=list, blank=True)
    insurance_bet = models.DecimalField(
        "apuesta de seguro", max_digits=12, decimal_places=2, default=Decimal("0")
    )
    net_result = models.DecimalField(
        "resultado neto", max_digits=12, decimal_places=2, null=True, blank=True
    )
    running_count_at_start = models.IntegerField("running count al empezar", default=0)
    # Estado completo del motor (apps.game.engine.Round.to_dict), carta oculta incluida.
    # Solo lo lee el motor: la API nunca lo devuelve tal cual.
    engine_state = models.JSONField("estado del motor", default=dict, blank=True)
    created_at = models.DateTimeField("inicio", auto_now_add=True, db_index=True)
    settled_at = models.DateTimeField("liquidación", null=True, blank=True)

    class Meta:
        verbose_name = "ronda"
        verbose_name_plural = "rondas"
        ordering = ["number"]
        constraints = [
            models.UniqueConstraint(fields=["session", "number"], name="game_round_session_number_unique"),
            models.CheckConstraint(condition=Q(number__gte=1), name="game_round_number_positive"),
            models.CheckConstraint(
                condition=Q(insurance_bet__gte=0), name="game_round_insurance_non_negative"
            ),
            models.CheckConstraint(
                condition=Q(status__in=RoundStatus.values), name="game_round_status_valid"
            ),
        ]

    def __str__(self):
        return f"Ronda {self.number} (partida {self.session_id})"


class Hand(models.Model):
    """Mano del jugador. `index` > 0 identifica las manos nacidas de una división."""

    Outcome = HandOutcome

    round = models.ForeignKey(Round, on_delete=models.CASCADE, related_name="hands")
    index = models.PositiveSmallIntegerField("índice")
    cards = models.JSONField("cartas", default=list, blank=True)
    bet = models.DecimalField("apuesta", max_digits=12, decimal_places=2)
    doubled = models.BooleanField("doblada", default=False)
    outcome = models.CharField(
        "resultado", max_length=10, choices=HandOutcome.choices, default=HandOutcome.PENDING
    )
    payout = models.DecimalField("pago", max_digits=12, decimal_places=2, null=True, blank=True)

    class Meta:
        verbose_name = "mano"
        verbose_name_plural = "manos"
        ordering = ["index"]
        constraints = [
            models.UniqueConstraint(fields=["round", "index"], name="game_hand_round_index_unique"),
            models.CheckConstraint(condition=Q(bet__gt=0), name="game_hand_bet_positive"),
            models.CheckConstraint(
                condition=Q(outcome__in=HandOutcome.values), name="game_hand_outcome_valid"
            ),
        ]

    def __str__(self):
        return f"Mano {self.index} (ronda {self.round_id})"


class Decision(models.Model):
    """Decisión del jugador en una mano, con la jugada correcta según la estrategia básica.

    Es la base de las estadísticas de precisión y de errores frecuentes.
    """

    Action = Action

    hand = models.ForeignKey(Hand, on_delete=models.CASCADE, related_name="decisions")
    order = models.PositiveSmallIntegerField("orden")
    player_total = models.PositiveSmallIntegerField("total del jugador")
    is_soft = models.BooleanField("blanda")
    is_pair = models.BooleanField("pareja")
    dealer_upcard = models.PositiveSmallIntegerField("carta visible de la banca")  # As = 11
    action = models.CharField("acción", max_length=10, choices=Action.choices)
    correct_action = models.CharField("acción correcta", max_length=10, choices=Action.choices)
    is_correct = models.BooleanField("acierto")
    created_at = models.DateTimeField("fecha", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "decisión"
        verbose_name_plural = "decisiones"
        ordering = ["order"]
        indexes = [
            models.Index(
                fields=["player_total", "is_soft", "is_pair", "dealer_upcard"],
                name="game_decision_situation_idx",
            ),
        ]
        constraints = [
            models.UniqueConstraint(fields=["hand", "order"], name="game_decision_hand_order_unique"),
            models.CheckConstraint(condition=Q(order__gte=1), name="game_decision_order_positive"),
            models.CheckConstraint(
                condition=Q(player_total__gte=2, player_total__lte=21),
                name="game_decision_player_total_range",
            ),
            models.CheckConstraint(
                condition=Q(dealer_upcard__gte=2, dealer_upcard__lte=11),
                name="game_decision_dealer_upcard_range",
            ),
            models.CheckConstraint(
                condition=Q(action__in=Action.values), name="game_decision_action_valid"
            ),
            models.CheckConstraint(
                condition=Q(correct_action__in=Action.values),
                name="game_decision_correct_action_valid",
            ),
            models.CheckConstraint(
                condition=(
                    Q(is_correct=True, action=F("correct_action"))
                    | (Q(is_correct=False) & ~Q(action=F("correct_action")))
                ),
                name="game_decision_is_correct_consistent",
            ),
        ]

    def __str__(self):
        return f"{self.player_total} vs {self.dealer_upcard}: {self.action}"
