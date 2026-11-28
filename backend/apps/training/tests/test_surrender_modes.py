"""El ejercicio de estrategia básica respeta el modo de rendición: sin rendición, temprana (antes de
que la banca mire) o tardía (después de mirar, cuando ya se sabe que no tiene blackjack)."""

import pytest
from rest_framework.test import APIClient

from apps.game.rules import TableRules
from apps.training.drills import strategy_actions, strategy_answer
from apps.training.models import TrainingSession

SESSIONS = "/api/training/sessions/"


def rules(surrender):
    return TableRules(decks=6, dealer_hits_soft_17=False, double_after_split=True, surrender=surrender)


class TestDrills:
    @pytest.mark.parametrize(
        "cards, upcard, early, late, none",
        [
            (["10C", "6D"], "KS", "surrender", "surrender", "hit"),  # 16 contra 10: las dos se rinden
            (["10C", "4D"], "KS", "surrender", "hit", "hit"),  # 14 contra 10: solo la temprana
            (["10C", "5D"], "AS", "surrender", "hit", "hit"),  # 15 contra As (S17): solo la temprana
            (["10C", "6D"], "AS", "surrender", "surrender", "hit"),  # 16 contra As
            (["10C", "5D"], "KS", "surrender", "surrender", "hit"),  # 15 contra 10
            (["10C", "6D"], "9S", "surrender", "surrender", "hit"),  # 16 contra 9
            (["10C", "6D"], "6S", "stand", "stand", "stand"),
        ],
    )
    def test_respuesta_segun_el_modo(self, cards, upcard, early, late, none):
        assert strategy_answer(cards, upcard, rules("early")) == early
        assert strategy_answer(cards, upcard, rules("late")) == late
        assert strategy_answer(cards, upcard, rules("none")) == none

    @pytest.mark.parametrize("mode, can", [("early", True), ("late", True), ("none", False)])
    def test_jugadas_posibles(self, mode, can):
        assert ("surrender" in strategy_actions(["10C", "6D"], rules(mode))) is can


@pytest.fixture
def client(user):
    c = APIClient()
    c.force_login(user)
    return c


def start(client, **settings):
    r = client.post(SESSIONS, {"mode": "basic_strategy", "settings": settings}, format="json")
    assert r.status_code == 201, r.json()
    return r.json()


def grade(client, sid, cards, upcard, action):
    url = f"/api/training/sessions/{sid}/attempts/"
    return client.post(
        url, {"prompt": {"cards": cards, "dealer_upcard": upcard}, "answer": action, "response_ms": 1000}, format="json"
    )


class TestApi:
    def test_por_defecto_temprana(self, client):
        assert start(client)["settings"]["surrender"] == "early"

    @pytest.mark.parametrize("mode", ["none", "early", "late"])
    def test_se_guarda_el_modo(self, client, mode):
        data = start(client, surrender=mode)
        assert data["settings"]["surrender"] == mode
        assert TrainingSession.objects.get(pk=data["id"]).settings["surrender"] == mode

    @pytest.mark.parametrize("mode", ["tardia", True, False, ""])
    def test_modo_no_valido(self, client, mode):
        r = client.post(SESSIONS, {"mode": "basic_strategy", "settings": {"surrender": mode}}, format="json")
        assert r.status_code == 400
        assert "surrender" in r.json()["settings"]

    def test_tardia_14_contra_10_se_pide(self, client):
        sid = start(client, surrender="late")["id"]
        data = grade(client, sid, ["10C", "4D"], "KS", "surrender").json()
        assert (data["expected_answer"], data["is_correct"]) == ("hit", False)

    def test_temprana_14_contra_10_se_rinde(self, client):
        sid = start(client, surrender="early")["id"]
        data = grade(client, sid, ["10C", "4D"], "KS", "surrender").json()
        assert (data["expected_answer"], data["is_correct"]) == ("surrender", True)

    def test_tardia_permite_rendirse(self, client):
        sid = start(client, surrender="late")["id"]
        data = grade(client, sid, ["10C", "6D"], "KS", "surrender").json()
        assert (data["expected_answer"], data["is_correct"]) == ("surrender", True)
