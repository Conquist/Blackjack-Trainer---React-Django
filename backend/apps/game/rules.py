"""Reglas de mesa configurables. De momento son valores por defecto en memoria;
más adelante podrán guardarse por usuario en la base de datos."""

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class TableRules:
    decks: int = 6
    dealer_hits_soft_17: bool = False  # S17 (la banca se planta con 17 blando)
    blackjack_payout: str = "3:2"
    double_after_split: bool = True
    surrender: bool = True  # rendición temprana (antes de que la banca mire la carta oculta)
    insurance: bool = True
    max_splits: int = 3
    penetration: float = 0.75
    min_bet: int = 10
    max_bet: int = 500

    def to_dict(self) -> dict:
        return asdict(self)


DEFAULT_RULES = TableRules()
