from decimal import Decimal

import pytest
from django.db import DataError, IntegrityError, transaction

from apps.game.models import Decision, GameSession, Hand, Round
from apps.game.rules import DEFAULT_RULES
from apps.users.models import BalanceTransaction

pytestmark = pytest.mark.django_db


def assert_integrity_error(fn):
    # Un CHECK incumplido da IntegrityError; PostgreSQL rechaza antes un texto demasiado largo
    # con DataError (SQLite no limita la longitud). En los dos casos la BD no guarda el dato.
    with pytest.raises((IntegrityError, DataError)), transaction.atomic():
        fn()


@pytest.fixture
def session(user):
    return GameSession.objects.create(user=user)


@pytest.fixture
def round_(session):
    return Round.objects.create(session=session, number=1)


@pytest.fixture
def hand(round_):
    return Hand.objects.create(round=round_, index=0, bet=Decimal("25"))


def make_decision(hand, **kwargs):
    data = dict(
        order=1,
        player_total=16,
        is_soft=False,
        is_pair=False,
        dealer_upcard=10,
        action="stand",
        correct_action="hit",
        is_correct=False,
    )
    data.update(kwargs)
    return Decision.objects.create(hand=hand, **data)


class TestGameSession:
    def test_reglas_por_defecto_coinciden_con_las_de_la_mesa(self, session):
        session.refresh_from_db()
        for field, value in DEFAULT_RULES.to_dict().items():
            assert getattr(session, field) == value, field

    def test_reglas_por_defecto_concretas(self, session):
        session.refresh_from_db()
        assert session.decks == 6
        assert session.dealer_hits_soft_17 is False
        assert session.blackjack_payout == "3:2"
        assert session.double_after_split is True
        assert session.insurance is True
        assert session.penetration == 0.75

    def test_rendicion_activada_por_defecto_pero_configurable(self, session, user):
        session.refresh_from_db()
        assert session.surrender == "early"
        other = GameSession.objects.create(user=user, surrender="none")
        other.refresh_from_db()
        assert other.surrender == "none"

    def test_estado_inicial(self, session):
        session.refresh_from_db()
        assert session.shoe == []
        assert session.started_at is not None
        assert session.ended_at is None

    @pytest.mark.parametrize("decks", [1, 8])
    def test_barajas_en_los_limites_se_permiten(self, user, decks):
        GameSession.objects.create(user=user, decks=decks)

    @pytest.mark.parametrize("decks", [0, 9])
    def test_barajas_fuera_de_rango_no_se_pueden_guardar(self, user, decks):
        assert_integrity_error(lambda: GameSession.objects.create(user=user, decks=decks))

    @pytest.mark.parametrize("penetration", [0.49, 0.91])
    def test_penetracion_fuera_de_rango_no_se_puede_guardar(self, user, penetration):
        assert_integrity_error(
            lambda: GameSession.objects.create(user=user, penetration=penetration)
        )

    def test_pago_6_5_se_permite(self, user):
        GameSession.objects.create(user=user, blackjack_payout="6:5")

    def test_pago_invalido_no_se_puede_guardar(self, user):
        assert_integrity_error(
            lambda: GameSession.objects.create(user=user, blackjack_payout="2:1")
        )

    @pytest.mark.parametrize("max_splits", [-1, 5])
    def test_maximo_de_divisiones_fuera_de_rango_no_se_puede_guardar(self, user, max_splits):
        assert_integrity_error(
            lambda: GameSession.objects.create(user=user, max_splits=max_splits)
        )

    def test_apuesta_minima_cero_no_se_puede_guardar(self, user):
        assert_integrity_error(lambda: GameSession.objects.create(user=user, min_bet=0))

    def test_apuesta_maxima_menor_que_la_minima_no_se_puede_guardar(self, user):
        assert_integrity_error(
            lambda: GameSession.objects.create(user=user, min_bet=50, max_bet=20)
        )


class TestRound:
    def test_valores_por_defecto(self, round_):
        round_.refresh_from_db()
        assert round_.status == Round.Status.IN_PROGRESS
        assert round_.dealer_cards == []
        assert round_.insurance_bet == Decimal("0")
        assert round_.net_result is None
        assert round_.running_count_at_start == 0
        assert round_.settled_at is None

    def test_numero_de_ronda_repetido_en_la_misma_partida_no_se_puede_guardar(
        self, session, round_
    ):
        assert_integrity_error(lambda: Round.objects.create(session=session, number=1))

    def test_mismo_numero_en_otra_partida_si_se_permite(self, user, round_):
        other = GameSession.objects.create(user=user)
        Round.objects.create(session=other, number=1)

    def test_numero_de_ronda_cero_no_se_puede_guardar(self, session):
        assert_integrity_error(lambda: Round.objects.create(session=session, number=0))

    def test_seguro_negativo_no_se_puede_guardar(self, session):
        assert_integrity_error(
            lambda: Round.objects.create(session=session, number=2, insurance_bet=Decimal("-1"))
        )

    def test_estado_invalido_no_se_puede_guardar(self, session):
        assert_integrity_error(
            lambda: Round.objects.create(session=session, number=2, status="pausada")
        )

    def test_rondas_salen_ordenadas_por_numero(self, session):
        Round.objects.create(session=session, number=2)
        Round.objects.create(session=session, number=1)
        assert [r.number for r in session.rounds.all()] == [1, 2]


class TestHand:
    def test_valores_por_defecto(self, hand):
        hand.refresh_from_db()
        assert hand.cards == []
        assert hand.doubled is False
        assert hand.outcome == Hand.Outcome.PENDING
        assert hand.payout is None

    def test_resultados_disponibles(self):
        assert set(Hand.Outcome.values) == {
            "pending", "win", "lose", "push", "blackjack", "surrender", "bust",
        }

    def test_indice_repetido_en_la_misma_ronda_no_se_puede_guardar(self, round_, hand):
        assert_integrity_error(
            lambda: Hand.objects.create(round=round_, index=0, bet=Decimal("25"))
        )

    def test_manos_divididas_tienen_indices_distintos(self, round_, hand):
        Hand.objects.create(round=round_, index=1, bet=Decimal("25"))
        assert [h.index for h in round_.hands.all()] == [0, 1]

    @pytest.mark.parametrize("bet", [Decimal("0"), Decimal("-5")])
    def test_apuesta_no_positiva_no_se_puede_guardar(self, round_, bet):
        assert_integrity_error(lambda: Hand.objects.create(round=round_, index=1, bet=bet))

    def test_indice_negativo_no_se_puede_guardar(self, round_):
        assert_integrity_error(
            lambda: Hand.objects.create(round=round_, index=-1, bet=Decimal("10"))
        )

    def test_resultado_invalido_no_se_puede_guardar(self, round_):
        assert_integrity_error(
            lambda: Hand.objects.create(
                round=round_, index=1, bet=Decimal("10"), outcome="empate"
            )
        )


class TestDecision:
    def test_decision_valida_se_guarda(self, hand):
        d = make_decision(hand)
        d.refresh_from_db()
        assert d.created_at is not None
        assert list(hand.decisions.all()) == [d]

    def test_acciones_disponibles(self):
        assert set(Decision.Action.values) == {"hit", "stand", "double", "split", "surrender"}

    def test_orden_repetido_en_la_misma_mano_no_se_puede_guardar(self, hand):
        make_decision(hand, order=1)
        assert_integrity_error(lambda: make_decision(hand, order=1))

    @pytest.mark.parametrize("upcard", [2, 11])
    def test_carta_de_la_banca_en_los_limites_se_permite(self, hand, upcard):
        make_decision(hand, dealer_upcard=upcard)

    @pytest.mark.parametrize("upcard", [1, 12])
    def test_carta_de_la_banca_fuera_de_rango_no_se_puede_guardar(self, hand, upcard):
        assert_integrity_error(lambda: make_decision(hand, dealer_upcard=upcard))

    @pytest.mark.parametrize("total", [1, 22])
    def test_total_del_jugador_fuera_de_rango_no_se_puede_guardar(self, hand, total):
        assert_integrity_error(lambda: make_decision(hand, player_total=total))

    def test_accion_invalida_no_se_puede_guardar(self, hand):
        assert_integrity_error(lambda: make_decision(hand, action="rezar"))

    def test_accion_correcta_invalida_no_se_puede_guardar(self, hand):
        assert_integrity_error(lambda: make_decision(hand, correct_action="rezar"))

    def test_acierto_marcado_con_accion_distinta_no_se_puede_guardar(self, hand):
        assert_integrity_error(
            lambda: make_decision(hand, action="stand", correct_action="hit", is_correct=True)
        )

    def test_fallo_marcado_con_la_accion_correcta_no_se_puede_guardar(self, hand):
        assert_integrity_error(
            lambda: make_decision(hand, action="hit", correct_action="hit", is_correct=False)
        )

    def test_acierto_coherente_se_guarda(self, hand):
        make_decision(hand, action="hit", correct_action="hit", is_correct=True)


class TestBorradoEnCascada:
    def test_borrar_usuario_borra_partidas_rondas_manos_y_decisiones(self, user, hand):
        make_decision(hand)
        user.delete()
        assert GameSession.objects.count() == 0
        assert Round.objects.count() == 0
        assert Hand.objects.count() == 0
        assert Decision.objects.count() == 0

    def test_movimiento_de_saldo_puede_apuntar_a_una_ronda(self, user, round_):
        tx = BalanceTransaction.objects.create(
            user=user, kind="bet", amount=Decimal("-25"), balance_after=Decimal("975"),
            round=round_,
        )
        assert list(round_.balance_transactions.all()) == [tx]

    def test_borrar_la_ronda_conserva_el_movimiento_de_saldo(self, user, session, round_):
        tx = BalanceTransaction.objects.create(
            user=user, kind="bet", amount=Decimal("-25"), balance_after=Decimal("975"),
            round=round_,
        )
        session.delete()
        tx.refresh_from_db()
        assert tx.round is None
