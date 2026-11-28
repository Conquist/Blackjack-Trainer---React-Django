"""Corrección de los ejercicios de entrenamiento (Python puro, sin base de datos).

- Running Count: suma Hi-Lo de las cartas que han salido.
- True Count: Running Count entre las barajas restantes, redondeado al entero más cercano;
  los ,5 se alejan del cero (+2,5 → +3 y −2,5 → −3), como el conteo de la mesa.
- Estrategia básica: la jugada correcta con las dos primeras cartas contra la carta visible de la
  banca, según las reglas de la sesión. Es la primera decisión de la mano, así que con rendición
  se decide antes de que la banca mire (rendición temprana), como en la tabla de la academia.
"""

import pytest

from apps.game.engine.cards import ONE_DECK
from apps.game.rules import TableRules
from apps.game.tests.test_engine_strategy import ACADEMY, ACADEMY_ACTIONS
from apps.training.drills import (
    parse_count,
    running_count_answer,
    strategy_actions,
    strategy_answer,
    true_count_answer,
)


def rules(decks=6, h17=False, das=True, surrender="early"):
    return TableRules(decks=decks, dealer_hits_soft_17=h17, double_after_split=das, surrender=surrender)


class TestHiLo:
    @pytest.mark.parametrize("rank", ["2", "3", "4", "5", "6"])
    def test_del_2_al_6_suman_uno(self, rank):
        for suit in "SHDC":
            assert running_count_answer([rank + suit]) == 1

    @pytest.mark.parametrize("rank", ["7", "8", "9"])
    def test_del_7_al_9_no_cuentan(self, rank):
        for suit in "SHDC":
            assert running_count_answer([rank + suit]) == 0

    @pytest.mark.parametrize("rank", ["10", "J", "Q", "K", "A"])
    def test_dieces_y_ases_restan_uno(self, rank):
        for suit in "SHDC":
            assert running_count_answer([rank + suit]) == -1

    def test_secuencia_de_la_academia(self):
        # K −1, 4 +1, 7 0, 2 +1, A −1, 5 +1 = +1
        assert running_count_answer(["KS", "4H", "7D", "2C", "AS", "5H"]) == 1

    def test_conteo_negativo(self):
        assert running_count_answer(["KS", "QH", "AS", "10D", "9C", "JH"]) == -5

    def test_una_baraja_entera_suma_cero(self):
        assert running_count_answer(list(ONE_DECK)) == 0

    def test_seis_barajas_enteras_suman_cero(self):
        assert running_count_answer(list(ONE_DECK) * 6) == 0


class TestTrueCount:
    @pytest.mark.parametrize(
        "running, decks, expected",
        [
            (6, 3, 2),  # ejemplos de la academia
            (6, 1.5, 4),
            (-4, 4, -1),
            (3, 0.5, 6),
            (0, 4, 0),
        ],
    )
    def test_divisiones_exactas(self, running, decks, expected):
        assert true_count_answer(running, decks) == expected

    @pytest.mark.parametrize(
        "running, decks, expected",
        [
            (7, 3, 2),  # 2,33
            (8, 3, 3),  # 2,67
            (7, 2.5, 3),  # 2,8
            (-7, 3, -2),  # −2,33
            (-8, 3, -3),  # −2,67
            (-7, 2.5, -3),  # −2,8
            (1, 1.5, 1),  # 0,67
        ],
    )
    def test_redondeo_al_entero_mas_cercano(self, running, decks, expected):
        assert true_count_answer(running, decks) == expected

    @pytest.mark.parametrize(
        "running, decks, expected",
        [
            (5, 2, 3),  # 2,5
            (-5, 2, -3),  # −2,5
            (2, 4, 1),  # 0,5
            (-2, 4, -1),  # −0,5
            (3, 6, 1),  # 0,5
            (-9, 6, -2),  # −1,5
        ],
    )
    def test_los_medios_se_alejan_del_cero(self, running, decks, expected):
        assert true_count_answer(running, decks) == expected

    @pytest.mark.parametrize("running, decks", [(-1, 4), (1, 4), (-1, 5.5)])
    def test_cerca_de_cero_es_cero_sin_signo(self, running, decks):
        result = true_count_answer(running, decks)
        assert result == 0
        assert isinstance(result, int)
        assert str(result) == "0"


class TestRespuestaNumerica:
    @pytest.mark.parametrize(
        "text, value",
        [
            ("3", 3),
            ("+3", 3),
            ("-2", -2),
            ("−2", -2),  # signo menos tipográfico
            (" 4 ", 4),
            ("0", 0),
            ("-0", 0),
            ("+0", 0),
            ("999", 999),
        ],
    )
    def test_validas(self, text, value):
        assert parse_count(text) == value

    @pytest.mark.parametrize(
        "text",
        ["", "   ", "abc", "2,5", "2.5", "++3", "3-", "+", "-", "1e3", "1_000", "1000", "٣", "+ 3"],
    )
    def test_no_validas(self, text):
        with pytest.raises(ValueError):
            parse_count(text)


# Columnas de la tabla: carta visible de la banca. Cualquier carta de 10 va en la misma columna.
COLUMNS = [["2S"], ["3S"], ["4S"], ["5S"], ["6S"], ["7S"], ["8S"], ["9S"], ["10S", "JS", "QS", "KS"], ["AS"]]
TENS = ["10", "J", "Q", "K"]


def _ranks(value):
    return TENS if value == 10 else [str(value)]


def hands(kind, key):
    """Todas las manos de dos cartas de una fila de la tabla (con cada figura)."""
    if kind == "hard":
        return [
            [a + "C", b + "D"]
            for low in range(2, 10)
            for high in range(low + 1, 11)
            if low + high == key
            for a in _ranks(low)
            for b in _ranks(high)
        ]
    if kind == "soft":
        return [["AC", rank + "D"] for rank in _ranks(key - 11)]
    if key == "A":
        return [["AC", "AD"]]
    if key == "10":
        return [["10C", "10D"], ["10C", "KD"], ["JC", "QD"], ["KC", "KD"]]
    return [[key + "C", key + "D"]]


def test_tabla_completa_con_las_reglas_por_defecto():
    """Cada casilla de la tabla de la academia (6 barajas, S17, DAS y rendición temprana), con
    todas las manos de dos cartas de cada fila y todas las cartas de 10 de la banca."""
    wrong = []
    checked = 0
    for kind, rows in ACADEMY.items():
        for keys, moves in rows.items():
            for key in keys:
                for cards in hands(kind, key):
                    for ups, code in zip(COLUMNS, moves.split()):
                        for up in ups:
                            checked += 1
                            got = strategy_answer(cards, up, rules())
                            if got != ACADEMY_ACTIONS[code]:
                                wrong.append(f"{'-'.join(cards)} contra {up}: {got} en vez de {code}")
    assert wrong == []
    # 15 duras, 8 blandas y 10 parejas: no se ha saltado ninguna fila.
    assert sum(len(keys) for rows in ACADEMY.values() for keys in rows) == 33
    assert checked > 330


class TestLasReglasCuentan:
    def test_h17_dobla_11_contra_as(self):
        assert strategy_answer(["5C", "6D"], "AS", rules()) == "hit"
        assert strategy_answer(["5C", "6D"], "AS", rules(h17=True)) == "double"

    def test_sin_das_los_4_contra_5_se_piden(self):
        assert strategy_answer(["4C", "4D"], "5S", rules()) == "split"
        assert strategy_answer(["4C", "4D"], "5S", rules(das=False)) == "hit"

    def test_sin_rendicion_16_contra_10_se_pide(self):
        assert strategy_answer(["10C", "6D"], "KS", rules()) == "surrender"
        assert strategy_answer(["10C", "6D"], "KS", rules(surrender="none")) == "hit"

    def test_rendicion_temprana_15_contra_as(self):
        # Antes de que la banca mire, 15 contra As se rinde (la tabla tardía con S17 diría pedir).
        assert strategy_answer(["10C", "5D"], "AS", rules()) == "surrender"
        assert strategy_answer(["10C", "5D"], "AS", rules(surrender="none")) == "hit"

    def test_una_baraja_dobla_9_contra_2(self):
        assert strategy_answer(["4C", "5D"], "2S", rules()) == "hit"
        assert strategy_answer(["4C", "5D"], "2S", rules(decks=1)) == "double"

    def test_con_una_baraja_importan_las_cartas(self):
        # Rendición temprana con 1 baraja: 8-6 contra 10 se rinde; 10-4 no (Wizard of Odds).
        assert strategy_answer(["8C", "6D"], "KS", rules(decks=1)) == "surrender"
        assert strategy_answer(["10C", "4D"], "KS", rules(decks=1)) == "hit"


class TestJugadasPosibles:
    def test_sin_pareja_no_se_divide(self):
        assert set(strategy_actions(["10C", "6D"], rules())) == {"hit", "stand", "double", "surrender"}

    def test_con_pareja_se_divide(self):
        assert set(strategy_actions(["8C", "8D"], rules())) == {"hit", "stand", "double", "split", "surrender"}

    def test_un_10_y_una_figura_son_pareja(self):
        assert "split" in strategy_actions(["10C", "KD"], rules())

    def test_sin_rendicion_no_hay_rendirse(self):
        assert set(strategy_actions(["10C", "6D"], rules(surrender="none"))) == {"hit", "stand", "double"}
