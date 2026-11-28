"""Máquina de estados de una ronda contra la banca.

Fases: `insurance` (la banca muestra un As y se ofrece el seguro), `player` (decide el jugador,
mano a mano) y `settled` (liquidada). La banca juega sola entre `player` y `settled`.

La rendición depende de las reglas (`TableRules.surrender`):

- Temprana: con un 10 o un As visibles puedes rendirte antes de que la banca mire la carta
  oculta. Si eliges otra jugada, la banca mira primero y, con blackjack, la ronda termina sin
  aplicar tu jugada (solo pierdes la apuesta original).
- Tardía: la banca mira al repartir (o tras el seguro) y solo después se puede rendir; con su
  blackjack la ronda ya ha terminado y pierdes la apuesta entera.
- Sin rendición: nunca.

En ningún caso se rinde tras pedir, doblar o dividir: solo con las dos primeras cartas.
"""

from dataclasses import dataclass
from decimal import Decimal

from ..rules import SURRENDER_EARLY, SURRENDER_LATE, TableRules
from .cards import card_value, hand_total, is_blackjack, is_pair, is_soft, rank_of
from .shoe import Shoe

INSURANCE = "insurance"
PLAYER = "player"
SETTLED = "settled"

ACTIONS = ("hit", "stand", "double", "split", "surrender")
CENT = Decimal("0.01")
BLACKJACK_PROFIT = {"3:2": Decimal("1.5"), "6:5": Decimal("1.2")}


class IllegalAction(Exception):
    """La acción no está permitida en el estado actual de la ronda."""


def _money(x) -> Decimal:
    return Decimal(x).quantize(CENT)


@dataclass
class PlayerHand:
    cards: list
    bet: Decimal
    doubled: bool = False
    split: bool = False
    finished: bool = False
    outcome: str = "pending"
    payout: Decimal | None = None

    @property
    def total(self) -> int:
        return hand_total(self.cards)

    @property
    def soft(self) -> bool:
        return is_soft(self.cards)

    @property
    def is_blackjack(self) -> bool:
        """Solo cuenta como blackjack el de las dos primeras cartas, nunca tras dividir."""
        return not self.split and is_blackjack(self.cards)

    @property
    def is_bust(self) -> bool:
        return self.total > 21

    @property
    def is_split_aces(self) -> bool:
        return self.split and rank_of(self.cards[0]) == "A"

    def to_dict(self) -> dict:
        return {
            "cards": list(self.cards),
            "bet": str(self.bet),
            "doubled": self.doubled,
            "split": self.split,
            "finished": self.finished,
            "outcome": self.outcome,
            "payout": None if self.payout is None else str(self.payout),
        }

    @classmethod
    def from_dict(cls, d: dict) -> "PlayerHand":
        return cls(
            cards=list(d["cards"]),
            bet=Decimal(d["bet"]),
            doubled=d["doubled"],
            split=d["split"],
            finished=d["finished"],
            outcome=d["outcome"],
            payout=None if d["payout"] is None else Decimal(d["payout"]),
        )


class Round:
    def __init__(self, rules: TableRules, shoe: Shoe, bet=None):
        self.rules = rules
        self.shoe = shoe
        self.hands: list[PlayerHand] = []
        self.dealer_cards: list[str] = []
        self.active_index: int | None = None
        self.phase = PLAYER
        self.peek_pending = False
        self.insurance_bet = Decimal("0")
        self.insurance_payout = Decimal("0")
        self.net_result: Decimal | None = None
        # La carta oculta es del zapato actual. Deja de serlo si se acaba y se baraja otro a
        # mitad de ronda: entonces no cuenta para el conteo del zapato nuevo.
        self.hole_in_shoe = True
        if bet is not None:
            self._deal(Decimal(bet))

    # --- Reparto y carta oculta ---

    def _deal(self, bet: Decimal) -> None:
        p1, d1, p2, d2 = (self._draw() for _ in range(4))
        self.hole_in_shoe = True
        self.hands = [PlayerHand([p1, p2], bet)]
        self.dealer_cards = [d1, d2]
        self.active_index = 0

        up = card_value(d1)
        if up == 11 and self.rules.insurance:
            self.phase = INSURANCE
        elif up >= 10 and self.rules.surrender == SURRENDER_EARLY and self._can_surrender():
            self.peek_pending = True  # la banca mira cuando decidas algo que no sea rendirte
        else:
            self._peek()

    def _draw(self) -> str:
        if not self.shoe.cards:  # el zapato se baraja de nuevo al robar
            self.hole_in_shoe = False
        return self.shoe.draw()

    def hidden_cards(self) -> list[str]:
        """Cartas boca abajo que siguen en juego del zapato actual (para el conteo)."""
        if self.phase == SETTLED or not self.hole_in_shoe:
            return []
        return [self.dealer_cards[1]]

    def _peek(self) -> None:
        """La banca mira la carta oculta. Con blackjack (suyo o tuyo) la ronda termina ya."""
        self.peek_pending = False
        self.phase = PLAYER
        if is_blackjack(self.dealer_cards) or self.hands[0].is_blackjack:
            self._settle()

    # --- Acciones ---

    def hand_can_surrender(self) -> bool:
        """La mano sigue como al repartir: dos cartas, sin dividir y sin blackjack."""
        hand = self.hands[0]
        return len(self.hands) == 1 and not hand.split and len(hand.cards) == 2 and not hand.is_blackjack

    def _can_surrender(self) -> bool:
        mode = self.rules.surrender
        if mode == SURRENDER_EARLY:
            timing = self.phase in (INSURANCE, PLAYER)
        elif mode == SURRENDER_LATE:
            timing = self.phase == PLAYER and not self.peek_pending  # la banca ya ha mirado
        else:
            timing = False
        return timing and self.hand_can_surrender()

    @property
    def active_hand(self) -> PlayerHand | None:
        return None if self.active_index is None else self.hands[self.active_index]

    def legal_actions(self) -> list[str]:
        if self.phase == SETTLED:
            return []
        if self.phase == INSURANCE:
            actions = ["insurance", "no_insurance"]
            return actions + ["surrender"] if self._can_surrender() else actions

        hand = self.active_hand
        actions = ["hit", "stand"]
        if len(hand.cards) == 2 and (not hand.split or self.rules.double_after_split):
            actions.append("double")
        if is_pair(hand.cards) and len(self.hands) <= self.rules.max_splits:
            actions.append("split")
        if self._can_surrender():
            actions.append("surrender")
        return actions

    def cost_of(self, action: str) -> Decimal:
        """Fichas extra que cuesta la acción (doblar, dividir o el seguro)."""
        if action in ("double", "split"):
            return self.active_hand.bet
        if action == "insurance":
            return _money(self.hands[0].bet / 2)
        return Decimal("0")

    def act(self, action: str) -> None:
        if action not in self.legal_actions():
            raise IllegalAction(action)

        if action == "surrender":
            hand = self.hands[0]
            hand.outcome = "surrender"
            hand.finished = True
            self._settle()
            return

        if self.phase == INSURANCE:
            if action == "insurance":
                self.insurance_bet = self.cost_of("insurance")
            self._peek()
            return

        if self.peek_pending:
            self._peek()
            if self.phase == SETTLED:
                return

        getattr(self, f"_{action}")(self.active_hand)

    def _hit(self, hand: PlayerHand) -> None:
        hand.cards.append(self._draw())
        if hand.total >= 21:
            hand.finished = True
            self._advance()

    def _stand(self, hand: PlayerHand) -> None:
        hand.finished = True
        self._advance()

    def _double(self, hand: PlayerHand) -> None:
        hand.bet *= 2
        hand.doubled = True
        hand.cards.append(self._draw())
        hand.finished = True
        self._advance()

    def _split(self, hand: PlayerHand) -> None:
        second = hand.cards.pop()
        hand.split = True
        self.hands.insert(self.active_index + 1, PlayerHand([second], hand.bet, split=True))
        hand.cards.append(self._draw())
        if hand.is_split_aces or hand.total >= 21:
            hand.finished = True
        self._advance()

    def _advance(self) -> None:
        """Pasa a la siguiente mano sin terminar; las manos divididas reciben aquí su 2.ª carta."""
        i = self.active_index
        while i < len(self.hands):
            hand = self.hands[i]
            if len(hand.cards) == 1:
                hand.cards.append(self._draw())
                if hand.is_split_aces or hand.total >= 21:
                    hand.finished = True
            if not hand.finished:
                self.active_index = i
                return
            i += 1
        self._dealer_plays()
        self._settle()

    # --- Banca y liquidación ---

    def _dealer_plays(self) -> None:
        if all(h.is_bust for h in self.hands):
            return
        while True:
            total = hand_total(self.dealer_cards)
            soft17 = total == 17 and is_soft(self.dealer_cards)
            if total < 17 or (soft17 and self.rules.dealer_hits_soft_17):
                self.dealer_cards.append(self._draw())
            else:
                return

    def _settle(self) -> None:
        dealer_total = hand_total(self.dealer_cards)
        dealer_bj = is_blackjack(self.dealer_cards)
        bj_profit = BLACKJACK_PROFIT[self.rules.blackjack_payout]

        for h in self.hands:
            if h.outcome == "surrender":
                h.payout = h.bet / 2
            elif h.is_bust:
                h.outcome, h.payout = "bust", Decimal("0")
            elif h.is_blackjack:
                h.outcome, h.payout = ("push", h.bet) if dealer_bj else ("blackjack", h.bet * (1 + bj_profit))
            elif dealer_bj or h.total < dealer_total <= 21:
                h.outcome, h.payout = "lose", Decimal("0")
            elif h.total == dealer_total:
                h.outcome, h.payout = "push", h.bet
            else:
                h.outcome, h.payout = "win", h.bet * 2
            h.payout = _money(h.payout)
            h.finished = True

        self.insurance_payout = _money(self.insurance_bet * 3) if dealer_bj else Decimal("0")
        self.net_result = self.total_payout - self.total_staked
        self.phase = SETTLED
        self.active_index = None
        self.peek_pending = False

    @property
    def total_staked(self) -> Decimal:
        return sum((h.bet for h in self.hands), Decimal("0")) + self.insurance_bet

    @property
    def total_payout(self) -> Decimal:
        return sum((h.payout or Decimal("0") for h in self.hands), Decimal("0")) + self.insurance_payout

    # --- Persistencia ---

    def to_dict(self) -> dict:
        return {
            "phase": self.phase,
            "peek_pending": self.peek_pending,
            "dealer_cards": list(self.dealer_cards),
            "active_index": self.active_index,
            "hands": [h.to_dict() for h in self.hands],
            "insurance_bet": str(self.insurance_bet),
            "insurance_payout": str(self.insurance_payout),
            "net_result": None if self.net_result is None else str(self.net_result),
            "hole_in_shoe": self.hole_in_shoe,
        }

    @classmethod
    def from_dict(cls, data: dict, rules: TableRules, shoe: Shoe) -> "Round":
        r = cls(rules, shoe)
        r.phase = data["phase"]
        r.peek_pending = data["peek_pending"]
        r.dealer_cards = list(data["dealer_cards"])
        r.active_index = data["active_index"]
        r.hands = [PlayerHand.from_dict(h) for h in data["hands"]]
        r.insurance_bet = Decimal(data["insurance_bet"])
        r.insurance_payout = Decimal(data["insurance_payout"])
        r.net_result = None if data["net_result"] is None else Decimal(data["net_result"])
        r.hole_in_shoe = data.get("hole_in_shoe", True)
        return r
