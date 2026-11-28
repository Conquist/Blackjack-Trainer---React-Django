from rest_framework import serializers

from .engine import hand_total
from .rules import SURRENDER_MODES
from .engine.count import decks_remaining, seen_running_count, true_count
from .services import RULE_FIELDS, engine_of, round_in_progress, shoe_of


class TableRulesSerializer(serializers.Serializer):
    decks = serializers.IntegerField(min_value=1, max_value=8)
    dealer_hits_soft_17 = serializers.BooleanField()
    blackjack_payout = serializers.ChoiceField(choices=["3:2", "6:5"])
    double_after_split = serializers.BooleanField()
    surrender = serializers.ChoiceField(choices=SURRENDER_MODES)
    insurance = serializers.BooleanField()
    max_splits = serializers.IntegerField(min_value=0, max_value=4)
    penetration = serializers.FloatField(min_value=0.5, max_value=0.9)
    min_bet = serializers.IntegerField(min_value=1)
    max_bet = serializers.IntegerField(min_value=1)

    def validate(self, attrs):
        if attrs["min_bet"] > attrs["max_bet"]:
            raise serializers.ValidationError({"max_bet": ["La apuesta máxima no puede ser menor que la mínima."]})
        return attrs


class ActionSerializer(serializers.Serializer):
    action = serializers.CharField()


def bet_serializer(session, data):
    """Valida la apuesta según los límites de la partida."""
    field = serializers.IntegerField(min_value=session.min_bet, max_value=session.max_bet)
    return type("BetSerializer", (serializers.Serializer,), {"bet": field})(data=data)


def _money(value) -> str | None:
    return None if value is None else f"{value:.2f}"


def count_payload(remaining, hidden=()) -> dict:
    """Conteo Hi-Lo de las cartas vistas. Solo depende de lo que el jugador ya ha visto."""
    running = seen_running_count(remaining, hidden)
    unseen = len(remaining) + len(hidden)
    return {"running": running, "true": true_count(running, unseen), "decks_remaining": decks_remaining(unseen)}


def round_payload(rnd, engine, user, decision=None) -> dict:
    """Estado de la ronda para el jugador. La carta oculta solo se enseña al liquidar.

    `decision` es la última jugada comparada con la estrategia básica (`services.judge`).
    """
    settled = engine.phase == "settled"
    dealer = list(engine.dealer_cards) if settled else [engine.dealer_cards[0], None]
    return {
        "id": rnd.pk,
        "number": rnd.number,
        "status": rnd.status,
        "phase": engine.phase,
        "dealer": {"cards": dealer, "total": hand_total([c for c in dealer if c])},
        "hands": [
            {
                "cards": list(h.cards),
                "total": h.total,
                "soft": h.soft,
                "bet": _money(h.bet),
                "doubled": h.doubled,
                "outcome": h.outcome,
                "payout": _money(h.payout),
            }
            for h in engine.hands
        ],
        "active_hand": engine.active_index,
        "insurance_bet": _money(engine.insurance_bet),
        "legal_actions": engine.legal_actions(),
        "net_result": _money(engine.net_result),
        "balance": _money(user.virtual_balance),
        "decision": decision,
        "count": count_payload(engine.shoe.cards, engine.hidden_cards()),
    }


def session_payload(session, user) -> dict:
    rnd = round_in_progress(session)
    payload = round_payload(rnd, engine_of(rnd), user) if rnd else None
    return {
        "id": session.pk,
        "rules": TableRulesSerializer({f: getattr(session, f) for f in RULE_FIELDS}).data,
        "count": payload["count"] if payload else count_payload(shoe_of(session).cards),
        "round": payload,
    }
