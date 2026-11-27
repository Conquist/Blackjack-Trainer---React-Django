"""Une el motor de juego con la base de datos: partidas, rondas, manos y saldo virtual.

Cada operación va en una transacción y bloquea al usuario y la partida, de modo que el saldo
y el zapato no se pisan si llegan dos peticiones a la vez.
"""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Max
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import APIException

from apps.users.models import BalanceTransaction

from .engine import Round as EngineRound, Shoe, card_value, is_pair
from .engine.count import seen_running_count
from .engine.strategy import basic_strategy, hand_action
from .models import Action, Decision, GameSession, Hand, Round
from .rules import TableRules

RULE_FIELDS = list(TableRules.__dataclass_fields__)


class GameError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Jugada no válida."


class GameConflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Ya hay una ronda en juego."


def rules_of(session: GameSession) -> TableRules:
    return TableRules(**{f: getattr(session, f) for f in RULE_FIELDS})


def shoe_of(session: GameSession) -> Shoe:
    """Zapato guardado de la partida. Una partida sin rondas todavía no tiene zapato y se baraja
    uno; si ya ha jugado, un zapato vacío sigue vacío y se baraja al robar (lo nota la ronda)."""
    started = bool(session.shoe) or session.rounds.exists()
    return Shoe(session.decks, penetration=session.penetration, cards=session.shoe if started else None)


def current_session(user) -> GameSession:
    session = user.game_sessions.filter(ended_at__isnull=True).first()
    return session or GameSession.objects.create(user=user)


def round_in_progress(session: GameSession) -> Round | None:
    return session.rounds.filter(status=Round.Status.IN_PROGRESS).first()


def engine_of(rnd: Round, shoe: Shoe | None = None) -> EngineRound:
    session = rnd.session
    return EngineRound.from_dict(rnd.engine_state, rules_of(session), shoe or shoe_of(session))


def new_session(user, rules: dict) -> GameSession:
    with transaction.atomic():
        for session in GameSession.objects.select_for_update().filter(user=user, ended_at__isnull=True):
            if round_in_progress(session):
                raise GameConflict("Termina la ronda antes de cambiar las reglas.")
            session.ended_at = timezone.now()
            session.save(update_fields=["ended_at"])
        return GameSession.objects.create(user=user, **rules)


def _locked_user(user):
    return get_user_model().objects.select_for_update().get(pk=user.pk)


def _move_balance(user, kind: str, amount: Decimal, rnd: Round) -> None:
    user.virtual_balance += amount
    user.save(update_fields=["virtual_balance"])
    BalanceTransaction.objects.create(
        user=user, kind=kind, amount=amount, balance_after=user.virtual_balance, round=rnd
    )


def _ensure_funds(user, amount: Decimal) -> None:
    if amount > user.virtual_balance:
        raise GameError("No tienes saldo suficiente.")


def _save(rnd: Round, engine: EngineRound, shoe: Shoe, user) -> None:
    """Guarda el motor, el zapato, las manos y, si la ronda ha terminado, la liquida."""
    session = rnd.session
    session.shoe = shoe.cards
    session.save(update_fields=["shoe"])

    rnd.engine_state = engine.to_dict()
    rnd.dealer_cards = engine.dealer_cards
    rnd.insurance_bet = engine.insurance_bet
    for index, h in enumerate(engine.hands):
        Hand.objects.update_or_create(
            round=rnd,
            index=index,
            defaults={"cards": h.cards, "bet": h.bet, "doubled": h.doubled, "outcome": h.outcome, "payout": h.payout},
        )

    if engine.phase == "settled":
        rnd.status = Round.Status.SETTLED
        rnd.net_result = engine.net_result
        rnd.settled_at = timezone.now()
        if engine.total_payout > 0:
            _move_balance(user, BalanceTransaction.Kind.PAYOUT, engine.total_payout, rnd)
    rnd.save()


def start_round(user, session_id: int, bet: int):
    with transaction.atomic():
        user = _locked_user(user)
        session = get_object_or_404(GameSession.objects.select_for_update(), pk=session_id, user=user)
        if session.ended_at is not None:
            raise GameError("Esta partida ya ha terminado.")
        if round_in_progress(session):
            raise GameConflict("Termina la ronda en juego antes de repartir otra.")
        bet = Decimal(bet)
        _ensure_funds(user, bet)

        shoe = shoe_of(session)
        if shoe.needs_shuffle():
            shoe.shuffle()
        number = (session.rounds.aggregate(n=Max("number"))["n"] or 0) + 1
        rnd = Round.objects.create(
            session=session, number=number, running_count_at_start=seen_running_count(shoe.cards)
        )
        _move_balance(user, BalanceTransaction.Kind.BET, -bet, rnd)
        engine = EngineRound(rules_of(session), shoe, bet)
        _save(rnd, engine, shoe, user)
        return rnd, engine, user


def judge(engine: EngineRound, action: str) -> dict:
    """Compara la jugada con la estrategia básica, con la situación de la mano antes de jugar.

    Las jugadas de la mano se comparan con la jugada correcta para la mano; el seguro, con lo
    que toca durante el seguro (no tomarlo o rendirse).
    """
    hand = engine.active_hand
    correct = hand_action(engine) if action in Action.values else basic_strategy(engine)
    return {
        "action": action,
        "correct_action": correct,
        "is_correct": action == correct,
        "player_total": hand.total,
        "soft": hand.soft,
        "pair": is_pair(hand.cards),
        "dealer_upcard": card_value(engine.dealer_cards[0]),
    }


def _record(rnd: Round, hand_index: int, decision: dict) -> None:
    hand = rnd.hands.get(index=hand_index)
    Decision.objects.create(
        hand=hand,
        order=hand.decisions.count() + 1,
        player_total=decision["player_total"],
        is_soft=decision["soft"],
        is_pair=decision["pair"],
        dealer_upcard=decision["dealer_upcard"],
        action=decision["action"],
        correct_action=decision["correct_action"],
        is_correct=decision["is_correct"],
    )


def play(user, round_id: int, action: str):
    """Aplica la jugada. Devuelve también cómo era según la estrategia básica; las jugadas de
    la mano (no el seguro) se guardan como `Decision`."""
    with transaction.atomic():
        user = _locked_user(user)
        rnd = get_object_or_404(
            Round.objects.select_for_update().select_related("session"), pk=round_id, session__user=user
        )
        shoe = shoe_of(rnd.session)
        engine = engine_of(rnd, shoe)
        if action not in engine.legal_actions():
            raise GameError("Esa jugada no está permitida ahora.")
        _ensure_funds(user, engine.cost_of(action))

        decision = judge(engine, action)
        hand_index = engine.active_index
        staked = engine.total_staked
        engine.act(action)
        extra = engine.total_staked - staked  # 0 si la banca tenía blackjack al mirar
        if extra > 0:
            _move_balance(user, BalanceTransaction.Kind.BET, -extra, rnd)
        _save(rnd, engine, shoe, user)
        if action in Action.values:
            _record(rnd, hand_index, decision)
        return rnd, engine, user, decision
