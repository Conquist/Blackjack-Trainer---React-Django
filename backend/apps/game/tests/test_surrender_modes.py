"""Rendición configurable en la estrategia básica y en la API de la mesa.

La estrategia de la mesa respeta el modo: con rendición tardía se usan las R de las tablas de Wizard
of Odds (que son de rendición tardía); con temprana, además, sus casos propios antes de que la banca
mire; sin rendición, la segunda opción de cada casilla.
"""

from decimal import Decimal

import pytest

from apps.game.engine import Round, Shoe
from apps.game.engine.strategy import basic_strategy, hand_action
from apps.game.models import GameSession
from apps.game.rules import TableRules
from apps.users.models import BalanceTransaction

from .test_play_api import CURRENT, SESSIONS, actions_url, balance, client, session_id, stack, start  # noqa: F401


def deal(player, dealer, **rules):
    cards = [player[0], dealer[0], player[1], dealer[1]]
    return Round(TableRules(**rules), Shoe(decks=6, cards=cards, seed=0), Decimal("10"))


class TestEstrategiaSegunElModo:
    @pytest.mark.parametrize(
        "mode, expected", [("early", "surrender"), ("late", "surrender"), ("none", "hit")]
    )
    def test_16_contra_10(self, mode, expected):
        r = deal(("10S", "6H"), ("KD", "7C"), surrender=mode)
        assert hand_action(r) == expected
        assert basic_strategy(r) == expected

    @pytest.mark.parametrize("mode, expected", [("early", "surrender"), ("late", "hit"), ("none", "hit")])
    def test_14_contra_10_solo_con_temprana(self, mode, expected):
        r = deal(("10S", "4H"), ("KD", "7C"), surrender=mode)
        assert hand_action(r) == expected

    @pytest.mark.parametrize("mode, expected", [("early", "surrender"), ("late", "hit"), ("none", "hit")])
    def test_15_contra_as_solo_con_temprana(self, mode, expected):
        r = deal(("10S", "5H"), ("AS", "7C"), insurance=False, surrender=mode)
        assert hand_action(r) == expected

    def test_tardia_durante_el_seguro_no_se_rinde_todavia(self):
        r = deal(("10S", "6H"), ("AS", "7C"), insurance=True, surrender="late")
        assert basic_strategy(r) == "no_insurance"
        assert hand_action(r) == "surrender"  # lo que tocará en cuanto la banca mire

    def test_temprana_durante_el_seguro_se_rinde(self):
        r = deal(("10S", "6H"), ("AS", "7C"), insurance=True, surrender="early")
        assert basic_strategy(r) == "surrender"

    def test_sin_rendicion_durante_el_seguro(self):
        r = deal(("10S", "6H"), ("AS", "7C"), insurance=True, surrender="none")
        assert basic_strategy(r) == "no_insurance"
        assert hand_action(r) == "hit"


class TestReglasEnLaApi:
    def test_las_reglas_por_defecto_llevan_rendicion_temprana(self, client):  # noqa: F811
        assert client.get("/api/game/rules/").json()["surrender"] == "early"

    @pytest.mark.parametrize("mode", ["none", "early", "late"])
    def test_se_guarda_el_modo_elegido(self, client, user, mode):  # noqa: F811
        r = client.post(SESSIONS, {"surrender": mode}, format="json")
        assert r.status_code == 201
        assert r.json()["rules"]["surrender"] == mode
        assert GameSession.objects.get(pk=r.json()["id"]).surrender == mode
        assert client.get(CURRENT).json()["rules"]["surrender"] == mode

    @pytest.mark.parametrize("mode", ["tardia", "", None, True, 1])
    def test_modo_no_valido(self, client, mode):  # noqa: F811
        r = client.post(SESSIONS, {"surrender": mode}, format="json")
        assert r.status_code == 400
        assert "surrender" in r.json()

    def test_la_bd_no_admite_otro_modo(self, user):
        from django.db import DataError, IntegrityError, transaction

        # MySQL (modo estricto) lo rechaza por largo con DataError; SQLite, por el CHECK.
        with pytest.raises((IntegrityError, DataError)), transaction.atomic():
            GameSession.objects.create(user=user, surrender="a veces")


def new_session(client, mode):  # noqa: F811
    return client.post(SESSIONS, {"surrender": mode}, format="json").json()["id"]


def act(client, rid, action):  # noqa: F811
    return client.post(actions_url(rid), {"action": action}, format="json")


class TestRendicionEnLaMesa:
    def test_temprana_contra_blackjack_devuelve_la_mitad(self, client, user):  # noqa: F811
        sid = new_session(client, "early")
        stack(sid, ("10S", "6H"), ("KD", "AC"))
        data = start(client, sid, bet=20).json()
        assert "surrender" in data["legal_actions"]
        data = act(client, data["id"], "surrender").json()
        assert data["hands"][0]["outcome"] == "surrender"
        assert data["net_result"] == "-10.00"
        assert balance(user) == Decimal("990.00")
        assert BalanceTransaction.objects.filter(user=user, kind="payout").get().amount == Decimal("10.00")

    def test_tardia_contra_blackjack_se_pierde_todo(self, client, user):  # noqa: F811
        sid = new_session(client, "late")
        stack(sid, ("10S", "6H"), ("KD", "AC"))
        data = start(client, sid, bet=20).json()
        assert data["status"] == "settled"
        assert data["legal_actions"] == []
        assert data["net_result"] == "-20.00"
        assert act(client, data["id"], "surrender").status_code == 400
        assert balance(user) == Decimal("980.00")

    def test_tardia_sin_blackjack(self, client, user):  # noqa: F811
        sid = new_session(client, "late")
        stack(sid, ("10S", "6H"), ("KD", "7C"))
        data = start(client, sid, bet=20).json()
        assert "surrender" in data["legal_actions"]
        data = act(client, data["id"], "surrender").json()
        assert data["net_result"] == "-10.00"
        assert balance(user) == Decimal("990.00")

    def test_sin_rendicion_no_se_puede(self, client):  # noqa: F811
        sid = new_session(client, "none")
        stack(sid, ("10S", "6H"), ("9D", "7C"))
        data = start(client, sid).json()
        assert "surrender" not in data["legal_actions"]
        assert act(client, data["id"], "surrender").status_code == 400
