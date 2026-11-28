"""Estrategia básica según las reglas de la mesa (Wizard of Odds).

Hay tablas para 1 baraja, 2 barajas y 3 a 8 barajas (Wizard of Odds no tiene una propia para 3:
se usa la de 4-8), cada una con S17 y H17. Cada casilla es un código que ya tiene en cuenta
qué pasa si la jugada no se puede hacer:

    H pedir · S plantarse · Dh doblar o pedir · Ds doblar o plantarse · P dividir
    Ph dividir con DAS o pedir · Pd dividir con DAS o doblar · Ps dividir con DAS o plantarse
    Rh rendirse o pedir · Rs rendirse o plantarse · Rp rendirse o dividir
    Rpn rendirse si no hay DAS (si no, dividir)

Las tablas son de rendición tardía. La temprana (antes de que la banca mire contra un 10 o un
As) añade sus propios casos, en `_early_surrender`. Sin rendición, las R valen su segunda opción.
"""

from ..rules import SURRENDER_EARLY, SURRENDER_NONE, TableRules
from .cards import card_value, hand_total, is_pair, is_soft
from .round import INSURANCE, SETTLED, Round


def _rows(rows: dict) -> dict:
    """{"5-8": "H H …"} → {5: [...], 6: [...], 7: [...], 8: [...]}; las claves sueltas valen tal cual."""
    out = {}
    for label, moves in rows.items():
        moves = moves.split()
        assert len(moves) == 10, label
        if isinstance(label, str) and "-" in label:
            lo, hi = map(int, label.split("-"))
            out.update({n: moves for n in range(lo, hi + 1)})
        else:
            out[int(label) if isinstance(label, str) and label.isdigit() else label] = moves
    return out


def _with(base: dict, **changes) -> dict:
    return {kind: {**rows, **_rows(changes.get(kind, {}))} for kind, rows in base.items()}


# Columnas: carta visible de la banca 2, 3, 4, 5, 6, 7, 8, 9, 10, As.
# Parejas por el valor de la carta (As = 11); la de 5 y la de 10 se juegan por su total.

MULTI_S17 = {
    "hard": _rows({
        "4-8": "H H H H H H H H H H",
        "9": "H Dh Dh Dh Dh H H H H H",
        "10": "Dh Dh Dh Dh Dh Dh Dh Dh H H",
        "11": "Dh Dh Dh Dh Dh Dh Dh Dh Dh H",
        "12": "H H S S S H H H H H",
        "13-14": "S S S S S H H H H H",
        "15": "S S S S S H H H Rh H",
        "16": "S S S S S H H Rh Rh Rh",
    }),
    "soft": _rows({
        "13-14": "H H H Dh Dh H H H H H",
        "15-16": "H H Dh Dh Dh H H H H H",
        "17": "H Dh Dh Dh Dh H H H H H",
        "18": "S Ds Ds Ds Ds S S H H H",
    }),
    "pairs": _rows({
        "2-3": "Ph Ph P P P P H H H H",
        "4": "H H H Ph Ph H H H H H",
        "6": "Ph P P P P H H H H H",
        "7": "P P P P P P H H H H",
        "8": "P P P P P P P P P P",
        "9": "P P P P P S P P S S",
        "11": "P P P P P P P P P P",
    }),
}

MULTI_H17 = _with(
    MULTI_S17,
    hard={
        "11": "Dh Dh Dh Dh Dh Dh Dh Dh Dh Dh",
        "15": "S S S S S H H H Rh Rh",
        "17": "S S S S S S S S S Rs",
    },
    soft={
        "18": "Ds Ds Ds Ds Ds S S H H H",
        "19": "S S S S Ds S S S S S",
    },
    pairs={"8": "P P P P P P P P P Rp"},
)

ONE_S17 = {
    "hard": _rows({
        "4-7": "H H H H H H H H H H",
        "8": "H H H Dh Dh H H H H H",
        "9": "Dh Dh Dh Dh Dh H H H H H",
        "10": "Dh Dh Dh Dh Dh Dh Dh Dh H H",
        "11": "Dh Dh Dh Dh Dh Dh Dh Dh Dh Dh",
        "12": "H H S S S H H H H H",
        "13-15": "S S S S S H H H H H",
        "16": "S S S S S H H H Rh Rh",
    }),
    "soft": _rows({
        "13-16": "H H Dh Dh Dh H H H H H",
        "17": "Dh Dh Dh Dh Dh H H H H H",
        "18": "S Ds Ds Ds Ds S S H H S",
        "19": "S S S S Ds S S S S S",
    }),
    "pairs": _rows({
        "2": "Ph P P P P P H H H H",
        "3": "Ph Ph P P P P Ph H H H",
        "4": "H H Ph Pd Pd H H H H H",
        "6": "P P P P P Ph H H H H",
        "7": "P P P P P P Ph H Rs H",
        "8": "P P P P P P P P P P",
        "9": "P P P P P S P P S S",
        "11": "P P P P P P P P P P",
    }),
}

ONE_H17 = _with(
    ONE_S17,
    hard={
        "15": "S S S S S H H H H Rh",
        "17": "S S S S S S S S S Rs",
    },
    soft={"18": "S Ds Ds Ds Ds S S H H H"},
    pairs={
        "7": "P P P P P P Ph H Rs Rh",
        "9": "P P P P P S P P S Ps",
    },
)

TWO_S17 = {
    "hard": _rows({
        "4-8": "H H H H H H H H H H",
        "9": "Dh Dh Dh Dh Dh H H H H H",
        "10": "Dh Dh Dh Dh Dh Dh Dh Dh H H",
        "11": "Dh Dh Dh Dh Dh Dh Dh Dh Dh Dh",
        "12": "H H S S S H H H H H",
        "13-14": "S S S S S H H H H H",
        "15": "S S S S S H H H Rh H",
        "16": "S S S S S H H H Rh Rh",
    }),
    "soft": _rows({
        "13-14": "H H H Dh Dh H H H H H",
        "15-16": "H H Dh Dh Dh H H H H H",
        "17": "H Dh Dh Dh Dh H H H H H",
        "18": "S Ds Ds Ds Ds S S H H H",
    }),
    "pairs": _rows({
        "2-3": "Ph Ph P P P P H H H H",
        "4": "H H H Ph Ph H H H H H",
        "6": "P P P P P Ph H H H H",
        "7": "P P P P P P Ph H H H",
        "8": "P P P P P P P P P P",
        "9": "P P P P P S P P S S",
        "11": "P P P P P P P P P P",
    }),
}

TWO_H17 = _with(
    TWO_S17,
    hard={
        "15": "S S S S S H H H Rh Rh",
        "17": "S S S S S S S S S Rs",
    },
    soft={
        "14": "H H Dh Dh Dh H H H H H",
        "18": "Ds Ds Ds Ds Ds S S H H H",
        "19": "S S S S Ds S S S S S",
    },
    pairs={"8": "P P P P P P P P P Rpn"},
)


def _table(rules: TableRules) -> dict:
    h17 = rules.dealer_hits_soft_17
    if rules.decks == 1:
        return ONE_H17 if h17 else ONE_S17
    if rules.decks == 2:
        return TWO_H17 if h17 else TWO_S17
    return MULTI_H17 if h17 else MULTI_S17


def _resolve(code: str, legal, rules: TableRules) -> str:
    das = rules.double_after_split

    def double_or(other):
        return "double" if "double" in legal else other

    def surrender_or(other):
        return "surrender" if "surrender" in legal else other

    return {
        "H": lambda: "hit",
        "S": lambda: "stand",
        "Dh": lambda: double_or("hit"),
        "Ds": lambda: double_or("stand"),
        "P": lambda: "split",
        "Ph": lambda: "split" if das else "hit",
        "Pd": lambda: "split" if das else double_or("hit"),
        "Ps": lambda: "split" if das else "stand",
        "Rh": lambda: surrender_or("hit"),
        "Rs": lambda: surrender_or("stand"),
        "Rp": lambda: surrender_or("split"),
        "Rpn": lambda: "split" if das else surrender_or("split"),
    }[code]()


def _early_surrender(cards, up: int, rules: TableRules) -> bool:
    """Rendición temprana (Wizard of Odds): contra un As, duros de 5 a 7 y de 12 a 17 (y 2,2 con
    H17); contra un 10, duros de 14 a 16. Con 1 y 2 barajas hay excepciones según las cartas."""
    if up not in (10, 11) or is_soft(cards):
        return False
    total = hand_total(cards)
    values = sorted(card_value(c) for c in cards)
    if up == 11:
        if values == [2, 2]:
            return rules.dealer_hits_soft_17
        return 5 <= total <= 7 or 12 <= total <= 17
    if not 14 <= total <= 16:
        return False
    if rules.decks == 1 and (values in ([4, 10], [5, 9]) or (values == [8, 8] and rules.double_after_split)):
        return False
    if rules.decks == 2 and values == [4, 10]:
        return False
    return True


def correct_action(cards, dealer_upcard: str, rules: TableRules, legal, early: bool = False) -> str:
    """Jugada correcta entre las `legal` con esas cartas contra la carta visible de la banca.

    `early` indica que la banca aún no ha mirado la carta oculta (rendición temprana).
    """
    up = card_value(dealer_upcard)
    if early and "surrender" in legal and _early_surrender(cards, up, rules):
        return "surrender"

    table = _table(rules)
    column = up - 2
    total = hand_total(cards)
    if "split" in legal and is_pair(cards):
        row = table["pairs"].get(card_value(cards[0]))
        if row:
            return _resolve(row[column], legal, rules)
    if is_soft(cards):
        row = table["soft"].get(total)
        default = "H" if total <= 17 else "S"
    else:
        row = table["hard"].get(total)
        default = "H" if total <= 8 else "S"
    return _resolve(row[column] if row else default, legal, rules)


def _early(rnd: Round) -> bool:
    """La banca aún no ha mirado y la mesa tiene rendición temprana."""
    return rnd.rules.surrender == SURRENDER_EARLY and (rnd.phase == INSURANCE or rnd.peek_pending)


def _hand_legal(rnd: Round) -> list[str]:
    """Jugadas de la mano. Durante el seguro, las que tendrá en cuanto se decida (con rendición
    tardía, también rendirse si la banca no tiene blackjack)."""
    if rnd.phase != INSURANCE:
        return rnd.legal_actions()
    hand = rnd.hands[0]
    legal = ["hit", "stand", "double"]
    if is_pair(hand.cards) and len(rnd.hands) <= rnd.rules.max_splits:
        legal.append("split")
    if rnd.rules.surrender != SURRENDER_NONE and rnd.hand_can_surrender():
        legal.append("surrender")
    return legal


def hand_action(rnd: Round) -> str | None:
    """Jugada correcta para la mano activa (sin contar el seguro)."""
    if rnd.phase == SETTLED:
        return None
    return correct_action(rnd.active_hand.cards, rnd.dealer_cards[0], rnd.rules, _hand_legal(rnd), _early(rnd))


def basic_strategy(rnd: Round) -> str | None:
    """Lo que dice la estrategia básica ahora: durante el seguro, no tomarlo (o rendirse si ya se
    puede: con rendición tardía hay que esperar a que la banca mire)."""
    action = hand_action(rnd)
    if rnd.phase == INSURANCE:
        return "surrender" if action == "surrender" and "surrender" in rnd.legal_actions() else "no_insurance"
    return action
