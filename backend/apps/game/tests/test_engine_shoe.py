"""Zapato de 1 a 8 barajas: semilla, orden predefinido y penetración."""

from collections import Counter

import pytest

from apps.game.engine import Shoe

RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
SUITS = ["S", "H", "D", "C"]
ONE_DECK = {r + s for r in RANKS for s in SUITS}


def test_una_baraja_tiene_las_52_cartas_distintas():
    shoe = Shoe(decks=1, seed=1)
    assert shoe.remaining == 52
    assert set(shoe.cards) == ONE_DECK


def test_ocho_barajas_tienen_cada_carta_ocho_veces():
    shoe = Shoe(decks=8, seed=1)
    assert shoe.remaining == 416
    assert set(Counter(shoe.cards).values()) == {8}
    assert set(shoe.cards) == ONE_DECK


@pytest.mark.parametrize("decks", [0, 9, -1])
def test_numero_de_barajas_fuera_de_rango(decks):
    with pytest.raises(ValueError):
        Shoe(decks=decks)


@pytest.mark.parametrize("penetration", [0.4, 0.95])
def test_penetracion_fuera_de_rango(penetration):
    with pytest.raises(ValueError):
        Shoe(decks=6, penetration=penetration)


def test_misma_semilla_mismo_orden():
    assert Shoe(decks=6, seed=42).cards == Shoe(decks=6, seed=42).cards


def test_distinta_semilla_distinto_orden():
    assert Shoe(decks=6, seed=1).cards != Shoe(decks=6, seed=2).cards


def test_el_zapato_esta_barajado():
    assert Shoe(decks=1, seed=7).cards != sorted(Shoe(decks=1, seed=7).cards)


def test_zapato_predefinido_reparte_en_orden():
    shoe = Shoe(decks=1, cards=["AS", "10H", "5C"])
    assert [shoe.draw(), shoe.draw(), shoe.draw()] == ["AS", "10H", "5C"]
    assert shoe.remaining == 0


def test_repartir_quita_la_carta_del_zapato():
    shoe = Shoe(decks=1, seed=3)
    first = shoe.cards[0]
    assert shoe.draw() == first
    assert shoe.remaining == 51
    assert Counter(shoe.cards)[first] == 0


def test_penetracion_pide_barajar_al_llegar_al_corte():
    shoe = Shoe(decks=1, seed=1, penetration=0.75)  # corte en la carta 39 de 52
    for _ in range(38):
        shoe.draw()
    assert shoe.needs_shuffle() is False
    shoe.draw()
    assert shoe.needs_shuffle() is True


def test_la_penetracion_se_mide_sobre_el_zapato_completo():
    # 20 cartas de 312 (6 barajas): ya se ha pasado el corte del 75 %.
    assert Shoe(decks=6, cards=["2C"] * 20).needs_shuffle() is True
    assert Shoe(decks=6, cards=["2C"] * 200).needs_shuffle() is False


def test_barajar_rehace_el_zapato_completo():
    shoe = Shoe(decks=2, seed=5)
    for _ in range(80):
        shoe.draw()
    shoe.shuffle()
    assert shoe.remaining == 104
    assert set(Counter(shoe.cards).values()) == {2}
    assert shoe.needs_shuffle() is False


def test_si_se_vacia_a_mitad_de_ronda_se_rellena_con_un_zapato_nuevo():
    shoe = Shoe(decks=1, cards=["AS"], seed=9)
    assert shoe.draw() == "AS"
    card = shoe.draw()
    assert card in ONE_DECK
    assert shoe.remaining == 51
