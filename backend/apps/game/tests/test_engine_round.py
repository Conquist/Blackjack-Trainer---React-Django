"""Máquina de estados de la ronda, con zapatos predefinidos para que todo sea determinista.

Orden del reparto: jugador, banca (carta visible), jugador, banca (carta oculta) y después
las cartas que se pidan, en orden.
"""

import json
from decimal import Decimal

import pytest

from apps.game.engine import IllegalAction, Round, Shoe
from apps.game.rules import DEFAULT_RULES, TableRules


def deal(player, dealer, then=(), bet="10", **rules):
    cards = [player[0], dealer[0], player[1], dealer[1], *then]
    return Round(TableRules(**rules), Shoe(decks=6, cards=cards, seed=0), Decimal(bet))


def D(x):
    return Decimal(x)


def test_rendicion_temprana_activada_por_defecto():
    assert DEFAULT_RULES.surrender == "early"


class TestReparto:
    def test_orden_del_reparto(self):
        r = deal(("10S", "7H"), ("9D", "KC"))
        assert r.hands[0].cards == ["10S", "7H"]
        assert r.dealer_cards == ["9D", "KC"]
        assert r.hands[0].bet == D("10")
        assert r.phase == "player"
        assert r.active_index == 0

    def test_acciones_legales_al_empezar(self):
        assert deal(("10S", "6H"), ("9D", "7C"), surrender="early").legal_actions() == [
            "hit", "stand", "double", "surrender",
        ]
        assert deal(("10S", "6H"), ("9D", "7C"), surrender="none").legal_actions() == [
            "hit", "stand", "double",
        ]

    def test_con_pareja_se_puede_dividir(self):
        assert deal(("8S", "8H"), ("9D", "7C"), surrender="early").legal_actions() == [
            "hit", "stand", "double", "split", "surrender",
        ]


class TestPedirYPlantarse:
    def test_tras_pedir_solo_pedir_o_plantarse(self):
        r = deal(("10S", "2H"), ("9D", "7C"), then=["3C"])
        r.act("hit")
        assert r.hands[0].cards == ["10S", "2H", "3C"]
        assert r.legal_actions() == ["hit", "stand"]

    def test_plantarse_y_perder(self):
        r = deal(("10S", "7H"), ("9D", "KC"))
        r.act("stand")
        assert r.phase == "settled"
        assert r.hands[0].outcome == "lose"
        assert r.hands[0].payout == D("0")
        assert r.net_result == D("-10")
        assert r.legal_actions() == []

    def test_plantarse_y_ganar(self):
        r = deal(("10S", "9H"), ("10D", "7C"))
        r.act("stand")
        assert r.hands[0].outcome == "win"
        assert r.hands[0].payout == D("20")
        assert r.net_result == D("10")

    def test_empate(self):
        r = deal(("10S", "8H"), ("10D", "8C"))
        r.act("stand")
        assert r.hands[0].outcome == "push"
        assert r.hands[0].payout == D("10")
        assert r.net_result == D("0")

    def test_la_banca_se_pasa(self):
        r = deal(("10S", "2H"), ("10D", "6C"), then=["10H"])
        r.act("stand")
        assert r.dealer_cards == ["10D", "6C", "10H"]
        assert r.hands[0].outcome == "win"

    def test_al_llegar_a_21_la_mano_termina_sola(self):
        r = deal(("10S", "5H"), ("9D", "8C"), then=["6D"])
        r.act("hit")
        assert r.phase == "settled"
        assert r.hands[0].outcome == "win"

    def test_si_te_pasas_la_banca_no_pide(self):
        r = deal(("10S", "6H"), ("9D", "7C"), then=["10D", "10C"])
        r.act("hit")
        assert r.phase == "settled"
        assert r.hands[0].outcome == "bust"
        assert r.hands[0].payout == D("0")
        assert r.dealer_cards == ["9D", "7C"]


class TestBlackjack:
    def test_blackjack_paga_3_a_2(self):
        r = deal(("AS", "KH"), ("9D", "7C"), blackjack_payout="3:2")
        assert r.phase == "settled"
        assert r.hands[0].outcome == "blackjack"
        assert r.hands[0].payout == D("25")
        assert r.net_result == D("15")
        assert r.dealer_cards == ["9D", "7C"]

    def test_blackjack_paga_3_a_2_con_decimales(self):
        r = deal(("AS", "KH"), ("9D", "7C"), bet="25", blackjack_payout="3:2")
        assert r.hands[0].payout == D("62.50")

    def test_blackjack_paga_6_a_5(self):
        r = deal(("AS", "KH"), ("9D", "7C"), blackjack_payout="6:5")
        assert r.hands[0].payout == D("22")
        assert r.net_result == D("12")

    def test_blackjack_de_los_dos_es_empate(self):
        r = deal(("AH", "QC"), ("KD", "AS"))
        assert r.phase == "settled"
        assert r.hands[0].outcome == "push"
        assert r.hands[0].payout == D("10")

    def test_la_banca_mira_con_un_10_y_gana_con_blackjack(self):
        # Sin rendición no hay nada que decidir antes de mirar la carta oculta.
        r = deal(("10S", "9H"), ("KD", "AC"), surrender="none")
        assert r.phase == "settled"
        assert r.hands[0].outcome == "lose"
        assert r.legal_actions() == []


class TestSeguro:
    def test_se_ofrece_si_la_banca_muestra_un_as(self):
        r = deal(("10S", "9H"), ("AS", "7C"), insurance=True, surrender="none")
        assert r.phase == "insurance"
        assert r.legal_actions() == ["insurance", "no_insurance"]
        assert r.cost_of("insurance") == D("5")

    def test_seguro_con_blackjack_de_la_banca_paga_2_a_1(self):
        r = deal(("10S", "9H"), ("AS", "KC"), insurance=True)
        r.act("insurance")
        assert r.phase == "settled"
        assert r.hands[0].outcome == "lose"
        assert r.insurance_bet == D("5")
        assert r.insurance_payout == D("15")
        assert r.net_result == D("0")

    def test_seguro_sin_blackjack_de_la_banca_se_pierde(self):
        r = deal(("10S", "QH"), ("AS", "7C"), insurance=True)
        r.act("insurance")
        assert r.phase == "player"
        r.act("stand")
        assert r.hands[0].outcome == "win"
        assert r.insurance_payout == D("0")
        assert r.net_result == D("5")  # gana 10 y pierde los 5 del seguro

    def test_sin_seguro_y_blackjack_de_la_banca(self):
        r = deal(("10S", "9H"), ("AS", "KC"), insurance=True)
        r.act("no_insurance")
        assert r.phase == "settled"
        assert r.net_result == D("-10")

    def test_sin_la_regla_no_se_ofrece(self):
        r = deal(("10S", "9H"), ("AS", "7C"), insurance=False)
        assert r.phase == "player"
        assert "insurance" not in r.legal_actions()

    def test_sin_la_regla_la_banca_mira_igualmente(self):
        r = deal(("10S", "9H"), ("AS", "KC"), insurance=False, surrender="none")
        assert r.phase == "settled"
        assert r.hands[0].outcome == "lose"

    def test_blackjack_del_jugador_contra_un_as(self):
        r = deal(("AH", "KS"), ("AS", "7C"), insurance=True)
        assert r.phase == "insurance"
        r.act("no_insurance")
        assert r.phase == "settled"
        assert r.hands[0].outcome == "blackjack"
        assert r.hands[0].payout == D("25")


class TestBancaConSoft17:
    def test_s17_la_banca_se_planta(self):
        r = deal(("10S", "8H"), ("6D", "AS"), then=["4C"], dealer_hits_soft_17=False)
        r.act("stand")
        assert r.dealer_cards == ["6D", "AS"]
        assert r.hands[0].outcome == "win"

    def test_h17_la_banca_pide(self):
        r = deal(("10S", "8H"), ("6D", "AS"), then=["4C"], dealer_hits_soft_17=True)
        r.act("stand")
        assert r.dealer_cards == ["6D", "AS", "4C"]
        assert r.hands[0].outcome == "lose"


class TestDoblar:
    def test_doblar_da_una_carta_y_duplica_la_apuesta(self):
        r = deal(("6C", "5H"), ("6D", "10S"), then=["10H", "9C"])
        assert r.cost_of("double") == D("10")
        r.act("double")
        hand = r.hands[0]
        assert hand.cards == ["6C", "5H", "10H"]
        assert hand.doubled is True
        assert hand.bet == D("20")
        assert r.phase == "settled"
        assert hand.outcome == "win"
        assert hand.payout == D("40")
        assert r.net_result == D("20")

    def test_no_se_dobla_tras_pedir(self):
        r = deal(("5C", "3H"), ("6D", "10S"), then=["2C"])
        r.act("hit")
        with pytest.raises(IllegalAction):
            r.act("double")
        assert r.hands[0].cards == ["5C", "3H", "2C"]


class TestDividir:
    def test_dividir_crea_dos_manos_que_se_juegan_por_orden(self):
        r = deal(("8S", "8H"), ("6D", "10S"), then=["3C", "10D", "10C"], double_after_split=True)
        assert r.cost_of("split") == D("10")
        r.act("split")
        assert len(r.hands) == 2
        assert r.hands[0].cards == ["8S", "3C"]
        assert r.hands[1].cards == ["8H"]
        assert r.hands[1].bet == D("10")
        assert r.active_index == 0
        assert r.legal_actions() == ["hit", "stand", "double"]  # sin rendición tras dividir

        r.act("stand")
        assert r.active_index == 1
        assert r.hands[1].cards == ["8H", "10D"]

        r.act("stand")
        assert r.phase == "settled"
        assert [h.outcome for h in r.hands] == ["win", "win"]
        assert r.total_payout == D("40")
        assert r.net_result == D("20")

    def test_sin_das_no_se_dobla_tras_dividir(self):
        r = deal(("8S", "8H"), ("6D", "10S"), then=["3C"], double_after_split=False)
        r.act("split")
        assert r.legal_actions() == ["hit", "stand"]

    def test_ases_divididos_reciben_una_sola_carta(self):
        r = deal(("AS", "AH"), ("6D", "10S"), then=["KC", "9D", "10C"])
        r.act("split")
        assert r.hands[0].cards == ["AS", "KC"]
        assert r.hands[1].cards == ["AH", "9D"]
        assert r.phase == "settled"
        assert [h.outcome for h in r.hands] == ["win", "win"]

    def test_21_tras_dividir_no_es_blackjack(self):
        r = deal(("AS", "AH"), ("10D", "QS"), then=["KC", "9D"])
        r.act("split")
        assert r.hands[0].outcome == "win"
        assert r.hands[0].payout == D("20")
        assert r.hands[1].outcome == "push"

    def test_no_se_vuelven_a_dividir_ases(self):
        r = deal(("AS", "AH"), ("6D", "10S"), then=["AD", "9C", "10C"], max_splits=3)
        r.act("split")
        assert len(r.hands) == 2
        assert r.phase == "settled"

    def test_maximo_de_divisiones(self):
        r = deal(("8S", "8H"), ("6D", "10S"), then=["8D"], max_splits=1)
        r.act("split")
        assert "split" not in r.legal_actions()

        r = deal(("8S", "8H"), ("6D", "10S"), then=["8D"], max_splits=3)
        r.act("split")
        assert "split" in r.legal_actions()

    def test_redividir_crea_una_tercera_mano(self):
        r = deal(("8S", "8H"), ("6D", "10S"), then=["8D", "2C"], max_splits=3)
        r.act("split")
        r.act("split")
        assert len(r.hands) == 3
        assert r.hands[0].cards == ["8S", "2C"]
        assert [h.cards[0] for h in r.hands] == ["8S", "8D", "8H"]


class TestRendicion:
    def test_rendirse_devuelve_media_apuesta(self):
        r = deal(("10S", "6H"), ("9D", "7C"), surrender="early")
        r.act("surrender")
        assert r.phase == "settled"
        assert r.hands[0].outcome == "surrender"
        assert r.hands[0].payout == D("5")
        assert r.net_result == D("-5")
        assert r.dealer_cards == ["9D", "7C"]

    def test_sin_la_regla_no_se_puede(self):
        r = deal(("10S", "6H"), ("9D", "7C"), surrender="none")
        with pytest.raises(IllegalAction):
            r.act("surrender")

    def test_solo_con_las_dos_primeras_cartas(self):
        r = deal(("10S", "2H"), ("9D", "7C"), then=["2C"], surrender="early")
        r.act("hit")
        assert "surrender" not in r.legal_actions()


class TestRendicionTemprana:
    """La rendición es temprana: con un 10 o un As de la banca puedes rendirte antes de que
    mire la carta oculta. Si eliges otra cosa, la banca mira primero; con blackjack solo
    pierdes la apuesta original."""

    def test_contra_un_10_antes_de_mirar(self):
        r = deal(("10S", "6H"), ("KD", "AC"), surrender="early")
        assert r.phase == "player"
        assert "surrender" in r.legal_actions()
        r.act("surrender")
        assert r.phase == "settled"
        assert r.hands[0].outcome == "surrender"
        assert r.hands[0].payout == D("5")
        assert r.net_result == D("-5")

    def test_si_no_te_rindes_la_banca_mira_antes_de_tu_jugada(self):
        r = deal(("10S", "6H"), ("KD", "AC"), then=["5C"], surrender="early")
        r.act("hit")
        assert r.phase == "settled"
        assert r.hands[0].cards == ["10S", "6H"]
        assert r.hands[0].outcome == "lose"
        assert r.net_result == D("-10")

    def test_doblar_contra_blackjack_solo_pierde_la_apuesta_original(self):
        r = deal(("6C", "5H"), ("KD", "AC"), then=["10H"], surrender="early")
        r.act("double")
        assert r.phase == "settled"
        assert r.hands[0].doubled is False
        assert r.hands[0].bet == D("10")
        assert r.net_result == D("-10")

    def test_sin_blackjack_de_la_banca_la_jugada_sigue(self):
        r = deal(("10S", "2H"), ("KD", "7C"), then=["3C"], surrender="early")
        r.act("hit")
        assert r.phase == "player"
        assert r.hands[0].cards == ["10S", "2H", "3C"]

    def test_contra_un_as_se_ofrece_junto_al_seguro(self):
        r = deal(("10S", "6H"), ("AS", "KC"), insurance=True, surrender="early")
        assert r.phase == "insurance"
        assert r.legal_actions() == ["insurance", "no_insurance", "surrender"]
        r.act("surrender")
        assert r.hands[0].outcome == "surrender"
        assert r.net_result == D("-5")

    def test_contra_un_as_sin_seguro(self):
        r = deal(("10S", "6H"), ("AS", "KC"), insurance=False, surrender="early")
        assert r.phase == "player"
        r.act("surrender")
        assert r.hands[0].payout == D("5")

    def test_con_blackjack_propio_no_hay_rendicion(self):
        r = deal(("AH", "KS"), ("AS", "7C"), insurance=True, surrender="early")
        assert "surrender" not in r.legal_actions()


class TestAccionesIlegales:
    @pytest.mark.parametrize("action", ["fold", "", "insurance", "split"])
    def test_accion_no_permitida(self, action):
        r = deal(("10S", "6H"), ("9D", "7C"))
        with pytest.raises(IllegalAction):
            r.act(action)

    def test_nada_tras_liquidar(self):
        r = deal(("10S", "7H"), ("9D", "KC"))
        r.act("stand")
        with pytest.raises(IllegalAction):
            r.act("hit")


def test_el_estado_se_guarda_y_se_recupera():
    rules = TableRules(double_after_split=True)
    shoe = Shoe(decks=6, cards=["8S", "6D", "8H", "10S", "3C", "10D", "10C"], seed=0)
    r = Round(rules, shoe, Decimal("10"))
    r.act("split")

    data = json.loads(json.dumps(r.to_dict()))  # serializable a JSON
    r2 = Round.from_dict(data, rules, Shoe(decks=6, cards=list(shoe.cards), seed=0))
    assert r2.legal_actions() == r.legal_actions()
    assert [h.cards for h in r2.hands] == [h.cards for h in r.hands]
    assert r2.active_index == 0

    r2.act("stand")
    r2.act("stand")
    assert r2.phase == "settled"
    assert r2.net_result == D("20")
