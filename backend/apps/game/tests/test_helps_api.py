"""Ayudas de la mesa en la API: cada jugada se compara con la estrategia básica (y se guarda
como `Decision`) y la ronda lleva el conteo Hi-Lo de las cartas vistas."""

import pytest

from apps.game.engine.cards import ONE_DECK
from apps.game.engine.count import running_count
from apps.game.models import Decision, GameSession, Round

from .test_play_api import CURRENT, SESSIONS, actions_url, client, session_id, stack, start  # noqa: F401


def act(client, rid, action):  # noqa: F811
    return client.post(actions_url(rid), {"action": action}, format="json").json()


def real_stack(session_id, player, dealer, then=()):  # noqa: F811
    """Como `stack`, pero el resto es el zapato real (6 barajas) sin esas cartas: así el conteo cuadra."""
    session = GameSession.objects.get(pk=session_id)
    top = [player[0], dealer[0], player[1], dealer[1], *then]
    rest = list(ONE_DECK) * session.decks
    for card in top:
        rest.remove(card)
    session.shoe = top + rest
    session.save(update_fields=["shoe"])


class TestCorreccion:
    def test_jugada_correcta(self, client, session_id):  # noqa: F811
        stack(session_id, ("10S", "7H"), ("5D", "KC"))
        rid = start(client, session_id)
        data = act(client, rid.json()["id"], "stand")
        assert data["decision"] == {
            "action": "stand",
            "correct_action": "stand",
            "is_correct": True,
            "player_total": 17,
            "soft": False,
            "pair": False,
            "dealer_upcard": 5,
        }
        d = Decision.objects.get()
        assert (d.order, d.player_total, d.is_soft, d.is_pair, d.dealer_upcard) == (1, 17, False, False, 5)
        assert (d.action, d.correct_action, d.is_correct) == ("stand", "stand", True)
        assert d.hand.round_id == rid.json()["id"] and d.hand.index == 0

    def test_jugada_incorrecta(self, client, session_id):  # noqa: F811
        stack(session_id, ("5S", "6H"), ("6D", "10C"), then=["2C"])
        rid = start(client, session_id).json()["id"]
        data = act(client, rid, "hit")
        assert data["decision"]["action"] == "hit"
        assert data["decision"]["correct_action"] == "double"
        assert data["decision"]["is_correct"] is False
        assert Decision.objects.get().is_correct is False

    def test_se_guardan_en_orden_con_la_situacion_de_cada_momento(self, client, session_id):  # noqa: F811
        stack(session_id, ("10S", "2H"), ("9D", "7C"), then=["3C"])
        rid = start(client, session_id).json()["id"]
        act(client, rid, "hit")
        act(client, rid, "stand")
        rows = list(Decision.objects.values_list("order", "player_total", "action", "correct_action"))
        assert rows == [(1, 12, "hit", "hit"), (2, 15, "stand", "hit")]

    def test_blanda_y_as_de_la_banca(self, client, session_id):  # noqa: F811
        stack(session_id, ("AS", "7H"), ("3D", "9C"), then=["2C"])
        rid = start(client, session_id).json()["id"]
        data = act(client, rid, "double")
        assert data["decision"]["soft"] is True
        assert data["decision"]["player_total"] == 18
        assert data["decision"]["is_correct"] is True

    def test_pareja_y_manos_divididas(self, client, session_id):  # noqa: F811
        stack(session_id, ("8S", "8H"), ("6D", "10S"), then=["3C", "5D", "10C"])
        rid = start(client, session_id).json()["id"]
        first = act(client, rid, "split")["decision"]
        assert (first["pair"], first["player_total"], first["correct_action"]) == (True, 16, "split")
        act(client, rid, "hit")  # 8+3 = 11 contra 6: lo correcto es doblar
        act(client, rid, "stand")  # 16 contra 6
        act(client, rid, "stand")  # segunda mano: 8+10 = 18
        by_hand = [(d.hand.index, d.order, d.action, d.correct_action) for d in Decision.objects.order_by("id")]
        assert by_hand == [(0, 1, "split", "split"), (0, 2, "hit", "double"), (0, 3, "stand", "stand"),
                           (1, 1, "stand", "stand")]

    def test_rendicion_temprana_contra_10(self, client, session_id):  # noqa: F811
        stack(session_id, ("10S", "6H"), ("KD", "7C"), then=["2C"])
        rid = start(client, session_id).json()["id"]
        data = act(client, rid, "hit")
        assert data["decision"]["correct_action"] == "surrender"
        assert data["decision"]["dealer_upcard"] == 10

    def test_se_guarda_aunque_la_banca_tenga_blackjack_al_mirar(self, client, session_id):  # noqa: F811
        stack(session_id, ("10S", "6H"), ("KD", "AC"))
        rid = start(client, session_id).json()["id"]
        data = act(client, rid, "hit")
        assert data["status"] == "settled"
        assert data["decision"]["is_correct"] is False
        assert Decision.objects.count() == 1

    def test_seguro(self, client, session_id):  # noqa: F811
        stack(session_id, ("10S", "9H"), ("AS", "7C"))
        rid = start(client, session_id).json()["id"]
        data = act(client, rid, "insurance")
        assert data["decision"]["action"] == "insurance"
        assert data["decision"]["correct_action"] == "no_insurance"
        assert data["decision"]["is_correct"] is False
        assert data["decision"]["dealer_upcard"] == 11
        assert not Decision.objects.exists()  # el seguro no es una jugada de la mano

    def test_sin_seguro(self, client, session_id):  # noqa: F811
        stack(session_id, ("10S", "9H"), ("AS", "7C"))
        rid = start(client, session_id).json()["id"]
        data = act(client, rid, "no_insurance")
        assert (data["decision"]["correct_action"], data["decision"]["is_correct"]) == ("no_insurance", True)

    def test_rendirse_en_lugar_del_seguro(self, client, session_id):  # noqa: F811
        stack(session_id, ("10S", "6H"), ("AS", "7C"))
        rid = start(client, session_id).json()["id"]
        data = act(client, rid, "surrender")
        assert data["decision"]["is_correct"] is True
        d = Decision.objects.get()
        assert (d.action, d.correct_action, d.dealer_upcard) == ("surrender", "surrender", 11)

    def test_usa_las_reglas_de_la_partida(self, client):  # noqa: F811
        sid = client.post(SESSIONS, {"decks": 1}, format="json").json()["id"]
        stack(sid, ("4S", "5H"), ("2D", "7C"), then=["2C"])
        rid = start(client, sid).json()["id"]
        assert act(client, rid, "hit")["decision"]["correct_action"] == "double"  # 9 contra 2, una baraja

    def test_sin_decision_al_repartir_ni_al_volver(self, client, session_id):  # noqa: F811
        stack(session_id, ("10S", "7H"), ("5D", "KC"))
        assert start(client, session_id).json()["decision"] is None
        assert client.get(CURRENT).json()["round"]["decision"] is None


class TestConteo:
    def test_partida_nueva(self, client):  # noqa: F811
        data = client.get(CURRENT).json()
        assert data["count"] == {"running": 0, "true": 0.0, "decks_remaining": 6.0}

    @pytest.mark.parametrize("hole", ["KC", "5C", "8C"])
    def test_al_repartir_no_cuenta_la_carta_oculta(self, client, session_id, hole):  # noqa: F811
        real_stack(session_id, ("2C", "3D"), ("4H", hole))
        data = start(client, session_id).json()
        # +1 +1 +1 de las cartas vistas; quedan 309 cartas sin ver (5,9 barajas)
        assert data["count"] == {"running": 3, "true": 0.5, "decks_remaining": 5.9}
        assert client.get(CURRENT).json()["round"]["count"]["running"] == 3

    def test_al_liquidar_cuenta_la_carta_oculta_y_las_de_la_banca(self, client, session_id):  # noqa: F811
        real_stack(session_id, ("10S", "9H"), ("6D", "9C"), then=["4H"])
        rid = start(client, session_id).json()["id"]
        assert client.get(CURRENT).json()["round"]["count"]["running"] == 0
        data = act(client, rid, "stand")
        assert data["dealer"]["cards"] == ["6D", "9C", "4H"]
        assert data["count"]["running"] == 1  # −1 0 +1 0 +1

    def test_entre_rondas_sigue_el_mismo_zapato(self, client, session_id):  # noqa: F811
        real_stack(session_id, ("10S", "9H"), ("6D", "9C"), then=["4H", "2S", "3S", "5S", "7S"])
        rid = start(client, session_id).json()["id"]
        act(client, rid, "stand")
        assert client.get(CURRENT).json()["count"]["running"] == 1
        data = start(client, session_id).json()  # 2S 3S 5S vistas (+3), 7S oculta
        assert data["count"]["running"] == 4
        second = Round.objects.get(pk=data["id"])
        assert second.running_count_at_start == 1

    def test_al_barajar_vuelve_a_cero(self, client, session_id):  # noqa: F811
        GameSession.objects.filter(pk=session_id).update(shoe=["KC"] * 20)  # sin barajar, el conteo sería +20
        data = start(client, session_id).json()
        assert Round.objects.get(pk=data["id"]).running_count_at_start == 0
        visible = [data["dealer"]["cards"][0], *data["hands"][0]["cards"]]
        assert data["count"]["running"] == running_count(visible)


def test_conteo_si_se_baraja_a_mitad_de_ronda(client):  # noqa: F811
    """El conteo vuelve a empezar con el zapato nuevo: la carta oculta es del anterior y no cuenta."""
    sid = client.post(SESSIONS, {"decks": 1, "penetration": 0.9}, format="json").json()["id"]
    GameSession.objects.filter(pk=sid).update(shoe=["2C", "9D", "2D", "KS", "2H", "3C"])
    rid = start(client, sid).json()["id"]
    act(client, rid, "hit")
    act(client, rid, "hit")
    data = act(client, rid, "hit")  # 9 y el zapato se ha acabado: se baraja otro
    assert data["status"] == "in_progress"
    assert data["count"]["running"] == running_count(data["hands"][0]["cards"][-1:])
    assert data["count"]["decks_remaining"] == 1.0  # 51 cartas por ver
