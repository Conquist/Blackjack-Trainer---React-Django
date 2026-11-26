"""Cartas y valor de una mano (motor puro, sin base de datos)."""

import pytest

from apps.game.engine import card_value, hand_total, is_blackjack, is_pair, is_soft


@pytest.mark.parametrize(
    "code, value",
    [("AS", 11), ("2H", 2), ("9C", 9), ("10D", 10), ("JS", 10), ("QH", 10), ("KC", 10)],
)
def test_valor_de_cada_carta(code, value):
    assert card_value(code) == value


@pytest.mark.parametrize("code", ["1S", "11H", "AX", "", "10", "ZZ"])
def test_codigo_de_carta_invalido(code):
    with pytest.raises(ValueError):
        card_value(code)


@pytest.mark.parametrize(
    "cards, total, soft",
    [
        (["10S", "7H"], 17, False),
        (["AS", "6H"], 17, True),
        (["AS", "6H", "10C"], 17, False),  # el As pasa a valer 1
        (["AS", "AD"], 12, True),
        (["AS", "AD", "9C"], 21, True),
        (["AS", "AD", "AH", "AC"], 14, True),
        (["AS", "AD", "AH", "AC", "10S"], 14, False),
        (["AS", "KH"], 21, True),
        (["10S", "6H", "8C"], 24, False),  # pasada: no hay As que rebajar
        (["5S"], 5, False),
    ],
)
def test_total_y_mano_blanda(cards, total, soft):
    assert hand_total(cards) == total
    assert is_soft(cards) is soft


@pytest.mark.parametrize(
    "cards, expected",
    [
        (["AS", "KH"], True),
        (["10D", "AC"], True),
        (["AS", "5H", "5C"], False),  # 21 con tres cartas no es blackjack
        (["10S", "9H"], False),
    ],
)
def test_blackjack(cards, expected):
    assert is_blackjack(cards) is expected


@pytest.mark.parametrize(
    "cards, expected",
    [
        (["8S", "8H"], True),
        (["AS", "AD"], True),
        (["10S", "KH"], True),  # se dividen cartas del mismo valor
        (["8S", "9H"], False),
        (["8S", "8H", "8C"], False),
    ],
)
def test_pareja(cards, expected):
    assert is_pair(cards) is expected
