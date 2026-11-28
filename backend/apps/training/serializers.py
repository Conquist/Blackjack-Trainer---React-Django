"""Validación de sesiones e intentos de entrenamiento.

El navegador genera el ejercicio (`prompt`) y mide el tiempo; aquí se comprueba que el enunciado
encaja con la sesión y se calcula la respuesta correcta con `drills` (nunca se fía del cliente).
"""

from rest_framework import serializers

from apps.game.engine.cards import card_value, hand_total, is_blackjack, is_pair, is_soft, rank_of
from apps.game.rules import DEFAULT_RULES, SURRENDER_MODES, TableRules

from . import drills
from .models import TrainingAttempt, TrainingMode, TrainingSession
from .speeds import DEFAULT_SPEED_MS

MAX_RESPONSE_MS = 10 * 60 * 1000  # 10 minutos
MAX_RUNNING_COUNT = 99


# --- Ajustes de cada ejercicio ------------------------------------------------------------------


class RunningCountSettings(serializers.Serializer):
    cards = serializers.IntegerField(min_value=1, max_value=52, default=12)
    speed_ms = serializers.IntegerField(min_value=200, max_value=3000, default=DEFAULT_SPEED_MS)


class TrueCountSettings(serializers.Serializer):
    decks = serializers.IntegerField(min_value=1, max_value=8, default=6)


class StrategySettings(serializers.Serializer):
    """Las reglas que cambian la jugada, con los valores por defecto de la mesa."""

    decks = serializers.IntegerField(min_value=1, max_value=8, default=DEFAULT_RULES.decks)
    dealer_hits_soft_17 = serializers.BooleanField(default=DEFAULT_RULES.dealer_hits_soft_17)
    double_after_split = serializers.BooleanField(default=DEFAULT_RULES.double_after_split)
    surrender = serializers.ChoiceField(choices=SURRENDER_MODES, default=DEFAULT_RULES.surrender)


SETTINGS = {
    TrainingMode.RUNNING_COUNT: RunningCountSettings,
    TrainingMode.TRUE_COUNT: TrueCountSettings,
    TrainingMode.BASIC_STRATEGY: StrategySettings,
}


class StartSessionSerializer(serializers.Serializer):
    mode = serializers.ChoiceField(choices=TrainingMode.choices)
    settings = serializers.DictField(default=dict)

    def validate(self, attrs):
        settings = SETTINGS[attrs["mode"]](data=attrs["settings"])
        if not settings.is_valid():
            raise serializers.ValidationError({"settings": settings.errors})
        # Solo se guardan los ajustes del ejercicio, con los que falten por defecto.
        return {**attrs, "settings": dict(settings.validated_data)}


class TrainingSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TrainingSession
        fields = ["id", "mode", "settings", "started_at", "finished_at"]


class TrainingAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = TrainingAttempt
        fields = ["id", "order", "prompt", "expected_answer", "user_answer", "is_correct", "response_ms"]


# --- Intentos: enunciado, respuesta y corrección ------------------------------------------------


def _prompt_error(message):
    return serializers.ValidationError({"prompt": [message]})


def _valid_card(code) -> bool:
    try:
        rank_of(code)
    except ValueError:
        return False
    return True


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _count_answer(text) -> int:
    try:
        return drills.parse_count(text)
    except ValueError:
        raise serializers.ValidationError({"answer": ["Escribe un número entero."]}) from None


def _grade_running_count(prompt: dict, answer: str, settings: dict):
    cards = prompt.get("cards")
    if not isinstance(cards, list) or not all(_valid_card(c) for c in cards):
        raise _prompt_error("Las cartas no son válidas.")
    if len(cards) != settings["cards"]:
        raise _prompt_error(f"Tienen que ser {settings['cards']} cartas, como en los ajustes de la sesión.")
    return {"cards": cards}, drills.running_count_answer(cards), _count_answer(answer)


def _grade_true_count(prompt: dict, answer: str, settings: dict):
    running, decks = prompt.get("running_count"), prompt.get("decks_remaining")
    if not _is_int(running) or abs(running) > MAX_RUNNING_COUNT:
        raise _prompt_error(f"El Running Count tiene que ser un número entero entre −{MAX_RUNNING_COUNT} y {MAX_RUNNING_COUNT}.")
    if not (_is_int(decks) or isinstance(decks, float)) or not 0 < decks <= settings["decks"] or (decks * 2) % 1:
        raise _prompt_error(f"Las barajas restantes van en medias barajas, de 0,5 a {settings['decks']}.")
    prompt = {"running_count": running, "decks_remaining": decks}
    return prompt, drills.true_count_answer(running, decks), _count_answer(answer)


def _grade_strategy(prompt: dict, answer: str, settings: dict):
    cards, upcard = prompt.get("cards"), prompt.get("dealer_upcard")
    if not isinstance(cards, list) or len(cards) != 2 or not all(_valid_card(c) for c in cards):
        raise _prompt_error("La mano tiene que ser de dos cartas válidas.")
    if not _valid_card(upcard):
        raise _prompt_error("La carta de la banca no es válida.")
    if is_blackjack(cards):
        raise _prompt_error("Con blackjack no hay nada que decidir.")
    rules = TableRules(
        decks=settings["decks"],
        dealer_hits_soft_17=settings["dealer_hits_soft_17"],
        double_after_split=settings["double_after_split"],
        surrender=settings["surrender"],
    )
    if answer not in drills.strategy_actions(cards, rules):
        raise serializers.ValidationError({"answer": ["Esa jugada no se puede hacer con esta mano."]})
    # La situación de la mano queda guardada con el enunciado, como en las decisiones de la mesa.
    prompt = {
        "cards": cards,
        "dealer_upcard": upcard,
        "player_total": hand_total(cards),
        "soft": is_soft(cards),
        "pair": is_pair(cards),
        "dealer_value": card_value(upcard),
    }
    return prompt, drills.strategy_answer(cards, upcard, rules), answer


GRADERS = {
    TrainingMode.RUNNING_COUNT: _grade_running_count,
    TrainingMode.TRUE_COUNT: _grade_true_count,
    TrainingMode.BASIC_STRATEGY: _grade_strategy,
}


class AttemptSerializer(serializers.Serializer):
    """Intento de la sesión del contexto (`session`). Devuelve el enunciado normalizado y la corrección."""

    prompt = serializers.JSONField()
    answer = serializers.CharField(allow_blank=True, max_length=40, trim_whitespace=False)
    response_ms = serializers.IntegerField(min_value=0, max_value=MAX_RESPONSE_MS)

    def validate(self, attrs):
        session = self.context["session"]
        if not isinstance(attrs["prompt"], dict):
            raise _prompt_error("El enunciado no es válido.")
        prompt, expected, given = GRADERS[session.mode](attrs["prompt"], attrs["answer"], session.settings)
        return {
            "prompt": prompt,
            "expected_answer": str(expected),
            "user_answer": str(given),
            "is_correct": str(given) == str(expected),
            "response_ms": attrs["response_ms"],
        }
