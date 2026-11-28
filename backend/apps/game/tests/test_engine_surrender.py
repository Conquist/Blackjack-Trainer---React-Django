"""Rendición configurable: sin rendición, temprana o tardía.

- Sin rendición: nunca se puede rendir.
- Temprana: con las dos primeras cartas, ANTES de que la banca mire si tiene blackjack. Se recupera
  la mitad de la apuesta aunque la banca lo tenga.
- Tardía: solo DESPUÉS de que la banca mire. Si la banca tiene blackjack, la mano se pierde entera y
  no se llega a ofrecer la rendición.
- En ningún caso tras pedir carta, doblar o dividir.

Orden del reparto: jugador, banca (visible), jugador, banca (oculta) y las cartas que se pidan.
"""

from decimal import Decimal

import pytest

from apps.game.engine import IllegalAction, Round, Shoe
from apps.game.rules import DEFAULT_RULES, SURRENDER_MODES, TableRules

D = Decimal


def deal(player, dealer, then=(), bet="10", **rules):
    cards = [player[0], dealer[0], player[1], dealer[1], *then]
    return Round(TableRules(**rules), Shoe(decks=6, cards=cards, seed=0), D(bet))


def test_los_tres_modos():
    assert SURRENDER_MODES == ("none", "early", "late")
    assert DEFAULT_RULES.surrender == "early"


@pytest.mark.parametrize("mode", ["si", "", None, "tardia"])
def test_modo_no_valido(mode):
    with pytest.raises(ValueError):
        TableRules(surrender=mode)


class TestSinRendicion:
    @pytest.mark.parametrize("dealer", [("9D", "7C"), ("KD", "7C"), ("KD", "AC")], ids=["9", "10", "10 con BJ"])
    def test_no_se_ofrece(self, dealer):
        r = deal(("10S", "6H"), dealer, surrender="none")
        assert "surrender" not in r.legal_actions()
        with pytest.raises(IllegalAction):
            r.act("surrender")

    @pytest.mark.parametrize("hole", ["7C", "KC"], ids=["sin BJ", "con BJ"])
    def test_contra_un_as_tampoco(self, hole):
        r = deal(("10S", "6H"), ("AS", hole), insurance=True, surrender="none")
        assert r.legal_actions() == ["insurance", "no_insurance"]
        r.act("no_insurance")
        assert "surrender" not in r.legal_actions()

    def test_contra_un_10_la_banca_mira_al_repartir(self):
        r = deal(("10S", "6H"), ("KD", "AC"), surrender="none")
        assert r.phase == "settled"
        assert r.hands[0].outcome == "lose"
        assert r.net_result == D("-10")


class TestRendicionTemprana:
    @pytest.mark.parametrize("hole", ["7C", "AC"], ids=["sin BJ", "con BJ"])
    def test_contra_un_10_recupera_la_mitad(self, hole):
        r = deal(("10S", "6H"), ("KD", hole), surrender="early")
        assert r.phase == "player"
        assert "surrender" in r.legal_actions()
        r.act("surrender")
        assert r.phase == "settled"
        assert r.hands[0].outcome == "surrender"
        assert r.hands[0].payout == D("5.00")
        assert r.net_result == D("-5.00")

    @pytest.mark.parametrize("hole", ["7C", "KC"], ids=["sin BJ", "con BJ"])
    def test_contra_un_as_recupera_la_mitad(self, hole):
        r = deal(("10S", "6H"), ("AS", hole), insurance=True, surrender="early", bet="25")
        assert r.legal_actions() == ["insurance", "no_insurance", "surrender"]
        r.act("surrender")
        assert r.hands[0].outcome == "surrender"
        assert r.hands[0].payout == D("12.50")
        assert r.net_result == D("-12.50")

    @pytest.mark.parametrize("hole", ["7C", "KC"], ids=["sin BJ", "con BJ"])
    def test_contra_un_as_sin_seguro(self, hole):
        r = deal(("10S", "6H"), ("AS", hole), insurance=False, surrender="early")
        assert r.phase == "player"
        r.act("surrender")
        assert r.net_result == D("-5.00")

    def test_contra_carta_baja_tambien_se_puede(self):
        r = deal(("10S", "6H"), ("9D", "7C"), surrender="early")
        r.act("surrender")
        assert r.net_result == D("-5.00")


class TestRendicionTardia:
    def test_contra_un_10_con_blackjack_se_pierde_todo_sin_ofrecerla(self):
        r = deal(("10S", "6H"), ("KD", "AC"), surrender="late")
        assert r.phase == "settled"  # la banca mira al repartir
        assert r.legal_actions() == []
        assert r.hands[0].outcome == "lose"
        assert r.hands[0].payout == D("0")
        assert r.net_result == D("-10")
        with pytest.raises(IllegalAction):
            r.act("surrender")

    def test_contra_un_10_sin_blackjack_se_ofrece_tras_mirar(self):
        r = deal(("10S", "6H"), ("KD", "7C"), surrender="late")
        assert r.phase == "player"
        assert r.peek_pending is False  # ya ha mirado
        assert r.legal_actions() == ["hit", "stand", "double", "surrender"]
        r.act("surrender")
        assert r.hands[0].outcome == "surrender"
        assert r.hands[0].payout == D("5.00")
        assert r.net_result == D("-5.00")

    def test_contra_un_as_no_se_ofrece_durante_el_seguro(self):
        r = deal(("10S", "6H"), ("AS", "7C"), insurance=True, surrender="late")
        assert r.legal_actions() == ["insurance", "no_insurance"]
        with pytest.raises(IllegalAction):
            r.act("surrender")

    def test_contra_un_as_sin_blackjack_se_ofrece_tras_el_seguro(self):
        r = deal(("10S", "6H"), ("AS", "7C"), insurance=True, surrender="late")
        r.act("no_insurance")
        assert "surrender" in r.legal_actions()
        r.act("surrender")
        assert r.net_result == D("-5.00")

    def test_contra_un_as_con_blackjack_se_pierde_todo(self):
        r = deal(("10S", "6H"), ("AS", "KC"), insurance=True, surrender="late")
        r.act("no_insurance")
        assert r.phase == "settled"
        assert r.hands[0].outcome == "lose"
        assert r.net_result == D("-10")

    def test_contra_un_as_sin_seguro_con_blackjack_se_pierde_todo(self):
        r = deal(("10S", "6H"), ("AS", "KC"), insurance=False, surrender="late")
        assert r.phase == "settled"
        assert r.net_result == D("-10")

    def test_contra_un_as_sin_seguro_ni_blackjack_se_ofrece(self):
        r = deal(("10S", "6H"), ("AS", "7C"), insurance=False, surrender="late")
        assert "surrender" in r.legal_actions()
        r.act("surrender")
        assert r.net_result == D("-5.00")

    def test_contra_carta_baja(self):
        r = deal(("10S", "6H"), ("9D", "7C"), surrender="late")
        r.act("surrender")
        assert r.net_result == D("-5.00")


@pytest.mark.parametrize("mode", ["early", "late"])
class TestNuncaTrasOtraJugada:
    def test_tras_pedir(self, mode):
        r = deal(("10S", "2H"), ("9D", "7C"), then=["2C"], surrender=mode)
        r.act("hit")
        assert r.legal_actions() == ["hit", "stand"]
        with pytest.raises(IllegalAction):
            r.act("surrender")

    def test_tras_pedir_contra_un_10(self, mode):
        r = deal(("10S", "2H"), ("KD", "7C"), then=["2C"], surrender=mode)
        r.act("hit")
        assert "surrender" not in r.legal_actions()
        with pytest.raises(IllegalAction):
            r.act("surrender")

    def test_tras_doblar(self, mode):
        r = deal(("6C", "5H"), ("9D", "7C"), then=["2C"], surrender=mode)
        r.act("double")
        assert r.phase == "settled"
        with pytest.raises(IllegalAction):
            r.act("surrender")

    def test_tras_dividir(self, mode):
        r = deal(("8S", "8H"), ("9D", "7C"), then=["2C", "3D"], surrender=mode)
        r.act("split")
        assert len(r.hands) == 2
        assert r.hands[0].cards == ["8S", "2C"]  # dos cartas, pero tras dividir
        assert "surrender" not in r.legal_actions()
        with pytest.raises(IllegalAction):
            r.act("surrender")
        r.act("stand")
        assert "surrender" not in r.legal_actions()


@pytest.mark.parametrize("mode", ["none", "early", "late"])
def test_el_modo_se_guarda_con_la_ronda(mode):
    r = deal(("10S", "6H"), ("KD", "7C"), surrender=mode)
    again = Round.from_dict(r.to_dict(), r.rules, r.shoe)
    assert again.legal_actions() == r.legal_actions()
