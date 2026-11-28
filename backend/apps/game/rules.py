"""Reglas de mesa configurables. Cada partida (`GameSession`) guarda las suyas."""

from dataclasses import asdict, dataclass

# Rendición: sin rendición, temprana (antes de que la banca mire si tiene blackjack) o tardía
# (después de mirar: con blackjack de la banca ya no se ofrece).
SURRENDER_NONE = "none"
SURRENDER_EARLY = "early"
SURRENDER_LATE = "late"
SURRENDER_MODES = (SURRENDER_NONE, SURRENDER_EARLY, SURRENDER_LATE)
SURRENDER_LABELS = {SURRENDER_NONE: "Sin rendición", SURRENDER_EARLY: "Temprana", SURRENDER_LATE: "Tardía"}


@dataclass(frozen=True)
class TableRules:
    decks: int = 6
    dealer_hits_soft_17: bool = False  # S17 (la banca se planta con 17 blando)
    blackjack_payout: str = "3:2"
    double_after_split: bool = True
    surrender: str = SURRENDER_EARLY
    insurance: bool = True
    max_splits: int = 3
    penetration: float = 0.75
    min_bet: int = 10
    max_bet: int = 500

    def __post_init__(self):
        if self.surrender not in SURRENDER_MODES:
            raise ValueError(f"Rendición no válida: {self.surrender!r}")

    def to_dict(self) -> dict:
        return asdict(self)


DEFAULT_RULES = TableRules()
