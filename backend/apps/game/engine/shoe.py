"""Zapato de 1 a 8 barajas con semilla opcional y carta de corte (penetración)."""

import random

from .cards import ONE_DECK


class Shoe:
    """Las cartas restantes están en `cards`; se reparten desde el principio de la lista.

    `cards` permite fijar el orden (tests o un zapato guardado en la base de datos). La
    penetración se mide siempre sobre el zapato completo (`decks * 52`).
    """

    def __init__(self, decks: int = 6, seed=None, penetration: float = 0.75, cards=None):
        if not 1 <= decks <= 8:
            raise ValueError("El zapato tiene de 1 a 8 barajas.")
        if not 0.5 <= penetration <= 0.9:
            raise ValueError("La penetración va del 50 % al 90 %.")
        self.decks = decks
        self.penetration = penetration
        self._rng = random.Random(seed)
        if cards is None:
            self.shuffle()
        else:
            self.cards = list(cards)

    @property
    def size(self) -> int:
        return self.decks * 52

    @property
    def remaining(self) -> int:
        return len(self.cards)

    def shuffle(self) -> None:
        self.cards = list(ONE_DECK) * self.decks
        self._rng.shuffle(self.cards)

    def draw(self) -> str:
        # Si se vacía a mitad de ronda (muchas divisiones con pocas barajas), se baraja otro.
        if not self.cards:
            self.shuffle()
        return self.cards.pop(0)

    def needs_shuffle(self) -> bool:
        return self.size - self.remaining >= self.penetration * self.size
