"""Corrección de los ejercicios de entrenamiento. Python puro: usa el motor de juego, sin Django.

- Running Count: suma Hi-Lo de las cartas que han salido.
- True Count: Running Count entre las barajas restantes, redondeado al entero más cercano; los ,5
  se alejan del cero (+2,5 → +3 y −2,5 → −3), como el conteo de la mesa.
- Estrategia básica: la jugada correcta con las dos primeras cartas contra la carta visible de la
  banca, según las reglas. Es la primera decisión de la mano: con rendición temprana, contra un 10
  o un As se decide antes de que la banca mire, como en la tabla de la academia; con tardía, después
  de mirar (la banca no tiene blackjack); sin rendición, nunca se rinde.
"""

import re
from decimal import ROUND_HALF_UP, Decimal

from apps.game.engine.cards import is_pair
from apps.game.engine.count import running_count
from apps.game.engine.strategy import correct_action
from apps.game.rules import SURRENDER_EARLY, SURRENDER_NONE, TableRules

# Un conteo escrito por el usuario: signo opcional y hasta tres cifras (solo 0-9, nada de "٣").
_COUNT = re.compile(r"[+-]?[0-9]{1,3}")


def parse_count(text: str) -> int:
    """Lee un conteo: "3", "+3", "-2" o "−2" (signo menos tipográfico). Si no, ValueError."""
    cleaned = text.strip().replace("−", "-")
    if not _COUNT.fullmatch(cleaned):
        raise ValueError(f"No es un número entero: {text!r}")
    return int(cleaned)


def running_count_answer(cards) -> int:
    return running_count(cards)


def true_count_answer(running: int, decks_remaining: float) -> int:
    """Running Count entre las barajas restantes, al entero más cercano (los ,5 se alejan del cero)."""
    exact = Decimal(running) / Decimal(str(decks_remaining))
    return int(exact.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def strategy_actions(cards, rules: TableRules) -> list[str]:
    """Jugadas posibles con las dos primeras cartas: dividir solo con pareja y rendirse si se permite."""
    actions = ["hit", "stand", "double"]
    if is_pair(cards):
        actions.append("split")
    if rules.surrender != SURRENDER_NONE:
        actions.append("surrender")
    return actions


def strategy_answer(cards, dealer_upcard: str, rules: TableRules) -> str:
    """Jugada correcta con las dos primeras cartas: antes de que la banca mire la carta oculta si la
    rendición es temprana y después si es tardía."""
    early = rules.surrender == SURRENDER_EARLY
    return correct_action(cards, dealer_upcard, rules, strategy_actions(cards, rules), early=early)
