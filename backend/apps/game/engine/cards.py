"""Cartas como códigos de texto: valor + palo, p. ej. "AS" (As de picas) o "10H" (10 de corazones).

Palos: S (picas), H (corazones), D (diamantes), C (tréboles).
"""

RANKS = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")
SUITS = ("S", "H", "D", "C")
ONE_DECK = tuple(rank + suit for suit in SUITS for rank in RANKS)


def rank_of(code: str) -> str:
    if not isinstance(code, str) or len(code) < 2:
        raise ValueError(f"Carta no válida: {code!r}")
    rank, suit = code[:-1], code[-1]
    if rank not in RANKS or suit not in SUITS:
        raise ValueError(f"Carta no válida: {code!r}")
    return rank


def card_value(code: str) -> int:
    """Valor de blackjack: el As vale 11 (la mano lo rebaja a 1 si hace falta), las figuras 10."""
    rank = rank_of(code)
    if rank == "A":
        return 11
    if rank in ("J", "Q", "K"):
        return 10
    return int(rank)


def _total_and_soft(cards) -> tuple[int, bool]:
    total = sum(card_value(c) for c in cards)
    aces = sum(1 for c in cards if rank_of(c) == "A")
    while total > 21 and aces:
        total -= 10
        aces -= 1
    return total, aces > 0


def hand_total(cards) -> int:
    return _total_and_soft(cards)[0]


def is_soft(cards) -> bool:
    """Blanda: tiene un As que todavía cuenta como 11."""
    return _total_and_soft(cards)[1]


def is_blackjack(cards) -> bool:
    return len(cards) == 2 and hand_total(cards) == 21


def is_pair(cards) -> bool:
    """Pareja que se puede dividir: dos cartas del mismo valor (10 y K cuentan como pareja)."""
    return len(cards) == 2 and card_value(cards[0]) == card_value(cards[1])
