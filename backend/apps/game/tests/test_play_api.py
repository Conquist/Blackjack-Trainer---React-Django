"""API de la mesa: partidas, rondas y acciones, con el saldo y sus movimientos.

Para que las rondas sean deterministas, los tests colocan las primeras cartas del zapato en
`GameSession.shoe` (la base de datos guarda las cartas restantes) y lo completan con relleno
hasta el tamaño real, para que no se alcance la penetración.
"""

from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.game.models import GameSession, Hand, Round
from apps.users.models import BalanceTransaction

CURRENT = "/api/game/sessions/current/"
SESSIONS = "/api/game/sessions/"


def rounds_url(session_id):
    return f"/api/game/sessions/{session_id}/rounds/"


def actions_url(round_id):
    return f"/api/game/rounds/{round_id}/actions/"


@pytest.fixture
def client(user):
    c = APIClient()
    c.force_login(user)
    return c


@pytest.fixture
def session_id(client):
    return client.get(CURRENT).json()["id"]


def stack(session_id, player, dealer, then=()):
    """Coloca en el zapato: jugador, banca visible, jugador, banca oculta y lo que venga después."""
    session = GameSession.objects.get(pk=session_id)
    top = [player[0], dealer[0], player[1], dealer[1], *then]
    session.shoe = top + ["2C"] * (session.decks * 52 - len(top))
    session.save(update_fields=["shoe"])


def start(client, session_id, bet=25):
    return client.post(rounds_url(session_id), {"bet": bet}, format="json")


def balance(user):
    user.refresh_from_db()
    return user.virtual_balance


class TestSinSesion:
    @pytest.mark.parametrize(
        "method, url",
        [
            ("get", CURRENT),
            ("post", SESSIONS),
            ("post", rounds_url(1)),
            ("post", actions_url(1)),
            ("post", "/api/users/reload/"),
        ],
    )
    def test_401(self, db, method, url):
        assert getattr(APIClient(), method)(url, {}, format="json").status_code == 401


class TestPartida:
    def test_la_partida_actual_se_crea_con_las_reglas_por_defecto(self, client, user):
        r = client.get(CURRENT)
        assert r.status_code == 200
        data = r.json()
        assert data["round"] is None
        assert data["rules"]["decks"] == 6
        assert data["rules"]["blackjack_payout"] == "3:2"
        assert data["rules"]["surrender"] == "early"
        assert data["rules"]["dealer_hits_soft_17"] is False
        assert GameSession.objects.filter(user=user).count() == 1
        assert client.get(CURRENT).json()["id"] == data["id"]

    def test_nueva_partida_con_reglas_propias_cierra_la_anterior(self, client, user, session_id):
        r = client.post(
            SESSIONS,
            {"decks": 2, "dealer_hits_soft_17": True, "blackjack_payout": "6:5", "surrender": "none"},
            format="json",
        )
        assert r.status_code == 201
        rules = r.json()["rules"]
        assert (rules["decks"], rules["dealer_hits_soft_17"]) == (2, True)
        assert (rules["blackjack_payout"], rules["surrender"]) == ("6:5", "none")
        assert rules["double_after_split"] is True  # lo no indicado, por defecto
        assert GameSession.objects.get(pk=session_id).ended_at is not None
        assert client.get(CURRENT).json()["id"] == r.json()["id"]

    @pytest.mark.parametrize(
        "body, field",
        [
            ({"decks": 9}, "decks"),
            ({"decks": 0}, "decks"),
            ({"blackjack_payout": "7:5"}, "blackjack_payout"),
            ({"penetration": 0.95}, "penetration"),
            ({"max_splits": 5}, "max_splits"),
        ],
    )
    def test_reglas_invalidas(self, client, body, field):
        r = client.post(SESSIONS, body, format="json")
        assert r.status_code == 400
        assert field in r.json()

    def test_apuesta_minima_mayor_que_la_maxima(self, client):
        r = client.post(SESSIONS, {"min_bet": 50, "max_bet": 10}, format="json")
        assert r.status_code == 400

    def test_no_se_cambian_las_reglas_con_una_ronda_en_juego(self, client, session_id):
        stack(session_id, ("10S", "7H"), ("9D", "KS"))
        start(client, session_id)
        r = client.post(SESSIONS, {"decks": 2}, format="json")
        assert r.status_code == 409
        assert GameSession.objects.get(pk=session_id).ended_at is None


class TestEmpezarRonda:
    def test_cobra_la_apuesta_y_reparte(self, client, user, session_id):
        stack(session_id, ("10S", "7H"), ("9D", "KS"))
        r = start(client, session_id, bet=25)
        assert r.status_code == 201
        data = r.json()
        assert data["number"] == 1
        assert data["status"] == "in_progress"
        assert data["phase"] == "player"
        assert data["hands"][0]["cards"] == ["10S", "7H"]
        assert data["hands"][0]["total"] == 17
        assert data["hands"][0]["bet"] == "25.00"
        assert data["active_hand"] == 0
        assert data["legal_actions"] == ["hit", "stand", "double", "surrender"]
        assert data["balance"] == "975.00"

        assert balance(user) == Decimal("975.00")
        tx = BalanceTransaction.objects.get(user=user, kind="bet")
        assert (tx.amount, tx.balance_after) == (Decimal("-25"), Decimal("975"))
        rnd = Round.objects.get(session_id=session_id)
        assert Hand.objects.get(round=rnd).bet == Decimal("25")

    def test_la_carta_oculta_y_el_zapato_no_salen_en_la_respuesta(self, client, session_id):
        stack(session_id, ("10S", "7H"), ("9D", "KS"))
        r = start(client, session_id)
        assert r.json()["dealer"] == {"cards": ["9D", None], "total": 9}
        assert b"KS" not in r.content
        assert b"shoe" not in r.content

        again = client.get(CURRENT)
        assert again.json()["round"]["dealer"]["cards"] == ["9D", None]
        assert b"KS" not in again.content
        assert b"shoe" not in again.content

    @pytest.mark.parametrize("bet", [5, 501, 0, -10, "abc", None, 12.5])
    def test_apuesta_fuera_de_rango_o_invalida(self, client, user, session_id, bet):
        r = start(client, session_id, bet=bet)
        assert r.status_code == 400
        assert balance(user) == Decimal("1000")
        assert not Round.objects.exists()

    def test_apuesta_mayor_que_el_saldo(self, client, user, session_id):
        user.virtual_balance = Decimal("20")
        user.save()
        r = start(client, session_id, bet=25)
        assert r.status_code == 400
        assert balance(user) == Decimal("20")
        assert not Round.objects.exists()

    def test_no_hay_dos_rondas_a_la_vez(self, client, session_id):
        stack(session_id, ("10S", "7H"), ("9D", "KS"))
        start(client, session_id)
        assert start(client, session_id).status_code == 409

    def test_partida_de_otro_usuario(self, client, make_user):
        other = GameSession.objects.create(user=make_user())
        assert start(client, other.pk).status_code == 404

    def test_partida_terminada(self, client, session_id):
        client.post(SESSIONS, {}, format="json")
        assert start(client, session_id).status_code == 400

    def test_blackjack_al_repartir_se_liquida_al_momento(self, client, user, session_id):
        stack(session_id, ("AS", "KH"), ("9D", "7C"))
        data = start(client, session_id, bet=25).json()
        assert data["status"] == "settled"
        assert data["hands"][0]["outcome"] == "blackjack"
        assert data["net_result"] == "37.50"
        assert data["balance"] == "1037.50"
        assert balance(user) == Decimal("1037.50")

    def test_las_rondas_se_numeran(self, client, session_id):
        stack(session_id, ("AS", "KH"), ("9D", "7C"))
        assert start(client, session_id).json()["number"] == 1
        assert start(client, session_id).json()["number"] == 2

    def test_el_zapato_se_guarda_entre_rondas(self, client, session_id):
        stack(session_id, ("AS", "KH"), ("9D", "7C"), then=["5D", "4H"])
        start(client, session_id)
        shoe = GameSession.objects.get(pk=session_id).shoe
        assert shoe[:2] == ["5D", "4H"]
        assert len(shoe) == 312 - 4

    def test_al_llegar_a_la_penetracion_se_baraja(self, client, session_id):
        GameSession.objects.filter(pk=session_id).update(shoe=["2C"] * 20)
        start(client, session_id)
        assert len(GameSession.objects.get(pk=session_id).shoe) == 312 - 4


class TestAcciones:
    def test_plantarse_liquida_y_paga(self, client, user, session_id):
        stack(session_id, ("10S", "9H"), ("9D", "8S"))
        rid = start(client, session_id, bet=25).json()["id"]
        r = client.post(actions_url(rid), {"action": "stand"}, format="json")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "settled"
        assert data["phase"] == "settled"
        assert data["dealer"] == {"cards": ["9D", "8S"], "total": 17}
        assert data["hands"][0]["outcome"] == "win"
        assert data["hands"][0]["payout"] == "50.00"
        assert data["net_result"] == "25.00"
        assert data["legal_actions"] == []
        assert data["balance"] == "1025.00"

        rnd = Round.objects.get(pk=rid)
        assert rnd.status == Round.Status.SETTLED
        assert rnd.net_result == Decimal("25")
        assert rnd.settled_at is not None
        assert rnd.dealer_cards == ["9D", "8S"]
        hand = rnd.hands.get()
        assert (hand.outcome, hand.payout, hand.cards) == ("win", Decimal("50"), ["10S", "9H"])
        tx = BalanceTransaction.objects.get(user=user, kind="payout")
        assert (tx.amount, tx.balance_after, tx.round_id) == (Decimal("50"), Decimal("1025"), rid)

    def test_perder_no_crea_movimiento_de_pago(self, client, user, session_id):
        stack(session_id, ("10S", "7H"), ("9D", "KS"))
        rid = start(client, session_id, bet=25).json()["id"]
        data = client.post(actions_url(rid), {"action": "stand"}, format="json").json()
        assert data["net_result"] == "-25.00"
        assert balance(user) == Decimal("975")
        assert not BalanceTransaction.objects.filter(user=user, kind="payout").exists()

    def test_pedir_sigue_la_ronda(self, client, session_id):
        stack(session_id, ("10S", "2H"), ("9D", "7C"), then=["3C"])
        rid = start(client, session_id).json()["id"]
        data = client.post(actions_url(rid), {"action": "hit"}, format="json").json()
        assert data["status"] == "in_progress"
        assert data["hands"][0]["cards"] == ["10S", "2H", "3C"]
        assert data["legal_actions"] == ["hit", "stand"]
        assert data["dealer"]["cards"] == ["9D", None]

    @pytest.mark.parametrize("body", [{"action": "fold"}, {"action": "double"}, {}])
    def test_accion_ilegal(self, client, session_id, body):
        stack(session_id, ("10S", "2H"), ("9D", "7C"), then=["3C"])
        rid = start(client, session_id).json()["id"]
        client.post(actions_url(rid), {"action": "hit"}, format="json")
        r = client.post(actions_url(rid), body, format="json")
        assert r.status_code == 400
        assert len(Round.objects.get(pk=rid).hands.get().cards) == 3

    def test_nada_tras_liquidar(self, client, session_id):
        stack(session_id, ("10S", "7H"), ("9D", "KS"))
        rid = start(client, session_id).json()["id"]
        client.post(actions_url(rid), {"action": "stand"}, format="json")
        assert client.post(actions_url(rid), {"action": "hit"}, format="json").status_code == 400

    def test_doblar_cobra_otra_apuesta(self, client, user, session_id):
        stack(session_id, ("6C", "5H"), ("6D", "10S"), then=["10H", "9C"])
        rid = start(client, session_id, bet=25).json()["id"]
        data = client.post(actions_url(rid), {"action": "double"}, format="json").json()
        assert data["hands"][0]["bet"] == "50.00"
        assert data["hands"][0]["doubled"] is True
        assert data["balance"] == "1050.00"
        assert BalanceTransaction.objects.filter(user=user, kind="bet").count() == 2
        assert Round.objects.get(pk=rid).hands.get().doubled is True

    def test_doblar_contra_blackjack_no_cobra_el_doble(self, client, user, session_id):
        # Con un 10 visible la banca mira al actuar (rendición temprana): solo se pierde lo apostado.
        stack(session_id, ("6C", "5H"), ("KD", "AC"), then=["10H"])
        rid = start(client, session_id, bet=25).json()["id"]
        data = client.post(actions_url(rid), {"action": "double"}, format="json").json()
        assert data["status"] == "settled"
        assert data["hands"][0]["bet"] == "25.00"
        assert data["net_result"] == "-25.00"
        assert balance(user) == Decimal("975")
        assert BalanceTransaction.objects.filter(user=user, kind="bet").count() == 1

    def test_doblar_sin_saldo(self, client, user, session_id):
        user.virtual_balance = Decimal("30")
        user.save()
        stack(session_id, ("6C", "5H"), ("6D", "10S"), then=["10H", "9C"])
        rid = start(client, session_id, bet=25).json()["id"]
        r = client.post(actions_url(rid), {"action": "double"}, format="json")
        assert r.status_code == 400
        assert balance(user) == Decimal("5")
        assert Round.objects.get(pk=rid).hands.get().cards == ["6C", "5H"]

    def test_dividir_crea_otra_mano_y_cobra(self, client, user, session_id):
        stack(session_id, ("8S", "8H"), ("6D", "10S"), then=["3C", "10D", "10C"])
        rid = start(client, session_id, bet=25).json()["id"]
        data = client.post(actions_url(rid), {"action": "split"}, format="json").json()
        assert [h["cards"] for h in data["hands"]] == [["8S", "3C"], ["8H"]]
        assert data["balance"] == "950.00"
        assert Round.objects.get(pk=rid).hands.count() == 2

        client.post(actions_url(rid), {"action": "stand"}, format="json")
        data = client.post(actions_url(rid), {"action": "stand"}, format="json").json()
        assert data["status"] == "settled"
        assert data["net_result"] == "50.00"
        assert data["balance"] == "1050.00"
        outcomes = list(Round.objects.get(pk=rid).hands.values_list("outcome", flat=True))
        assert outcomes == ["win", "win"]

    def test_seguro_contra_blackjack_de_la_banca(self, client, user, session_id):
        stack(session_id, ("10S", "9H"), ("AS", "KC"))
        data = start(client, session_id, bet=20).json()
        assert data["phase"] == "insurance"
        assert data["legal_actions"] == ["insurance", "no_insurance", "surrender"]  # rendición temprana
        data = client.post(actions_url(data["id"]), {"action": "insurance"}, format="json").json()
        assert data["status"] == "settled"
        assert data["insurance_bet"] == "10.00"
        assert data["net_result"] == "0.00"
        assert balance(user) == Decimal("1000")
        assert Round.objects.get(pk=data["id"]).insurance_bet == Decimal("10")

    def test_ronda_de_otro_usuario(self, client, make_user):
        other = APIClient()
        other.force_login(make_user())
        sid = other.get(CURRENT).json()["id"]
        stack(sid, ("10S", "7H"), ("9D", "KS"))
        rid = start(other, sid).json()["id"]
        assert client.post(actions_url(rid), {"action": "stand"}, format="json").status_code == 404
