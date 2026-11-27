"""Conteo Hi-Lo: valores, running count de las cartas vistas y true count."""

import pytest

from apps.game.engine.cards import ONE_DECK
from apps.game.engine.count import hilo_value, running_count, seen_running_count, true_count


@pytest.mark.parametrize("rank, value", [
    ("2", 1), ("3", 1), ("4", 1), ("5", 1), ("6", 1),
    ("7", 0), ("8", 0), ("9", 0),
    ("10", -1), ("J", -1), ("Q", -1), ("K", -1), ("A", -1),
])
@pytest.mark.parametrize("suit", ["S", "H", "D", "C"])
def test_valores_hilo(rank, suit, value):
    assert hilo_value(rank + suit) == value


def test_carta_no_valida():
    with pytest.raises(ValueError):
        hilo_value("1S")


def test_running_count_suma_los_valores():
    assert running_count([]) == 0
    assert running_count(["2S", "5H", "KD", "9C", "AS", "6D"]) == 1


@pytest.mark.parametrize("decks", [1, 6, 8])
def test_un_zapato_entero_suma_cero(decks):
    assert running_count(list(ONE_DECK) * decks) == 0


class TestCartasVistas:
    """El zapato guarda solo las cartas que quedan: lo visto es el zapato completo menos eso."""

    def shoe(self, decks, top):
        rest = list(ONE_DECK) * decks
        for card in top:
            rest.remove(card)
        return list(top) + rest

    def test_zapato_sin_empezar(self):
        assert seen_running_count(self.shoe(6, [])) == 0

    def test_cuenta_lo_repartido(self):
        shoe = self.shoe(6, ["2S", "3H", "4D", "KC", "9S"])
        assert seen_running_count(shoe[5:]) == 2  # +1 +1 +1 −1 0

    def test_la_carta_oculta_no_cuenta_hasta_que_se_ve(self):
        shoe = self.shoe(6, ["2S", "3H", "4D", "KC"])
        assert seen_running_count(shoe[4:], hidden=["KC"]) == 3
        assert seen_running_count(shoe[4:]) == 2

    def test_no_depende_de_la_carta_oculta(self):
        for hole in ["2C", "KC", "8C"]:
            shoe = self.shoe(6, ["2S", "3H", "4D", hole])
            assert seen_running_count(shoe[4:], hidden=[hole]) == 3


@pytest.mark.parametrize("rc, unseen, tc", [
    (0, 312, 0.0),
    (3, 260, 0.6),     # 3 / 5 barajas
    (-5, 104, -2.5),   # −5 / 2 barajas
    (7, 78, 4.7),      # 7 / 1,5 barajas = 4,67
    (1, 312, 0.2),     # 1 / 6 = 0,17
    (1, 208, 0.3),     # 0,25: la mitad se redondea alejándose de cero
    (-1, 208, -0.3),
    (4, 26, 8.0),      # media baraja
])
def test_true_count(rc, unseen, tc):
    assert true_count(rc, unseen) == tc


def test_true_count_sin_cartas_por_ver():
    assert true_count(5, 0) == 0.0
