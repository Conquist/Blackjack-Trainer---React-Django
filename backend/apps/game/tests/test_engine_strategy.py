"""Estrategia básica según las reglas de la mesa.

Las tablas esperadas están copiadas casilla a casilla de Wizard of Odds:
- 1 y 2 barajas: los gráficos de S17 y H17 de wizardofodds.com/games/blackjack/strategy/1-deck/ y 2-decks/.
- 4 a 8 barajas: la tabla S17 de la academia (frontend/src/components/academy/StrategyTable.tsx)
  más los cambios de H17 de wizardofodds.com/games/blackjack/strategy/4-decks/.
- Rendición temprana: wizardofodds.com/games/blackjack/surrender/.

Códigos de Wizard of Odds: H pedir, S plantarse, Dh doblar o pedir, Ds doblar o plantarse,
P dividir, Ph dividir con DAS o pedir, Pd dividir con DAS o doblar, Ps dividir con DAS o
plantarse, Rh rendirse o pedir, Rs rendirse o plantarse, Rp rendirse o dividir, Rpn rendirse
si no hay DAS (si no, dividir).
"""

from decimal import Decimal

import pytest

from apps.game.engine import Round, Shoe
from apps.game.engine.strategy import basic_strategy, correct_action, hand_action
from apps.game.rules import TableRules

UPCARDS = ["2S", "3S", "4S", "5S", "6S", "7S", "8S", "9S", "KS", "AS"]

# Mano de ejemplo para cada fila: duras sin pareja, blandas de dos cartas y parejas.
HARD = {
    4: None, 5: ["2C", "3D"], 6: ["2C", "4D"], 7: ["2C", "5D"], 8: ["3C", "5D"], 9: ["4C", "5D"],
    10: ["4C", "6D"], 11: ["5C", "6D"], 12: ["10C", "2D"], 13: ["10C", "3D"], 14: ["10C", "4D"],
    15: ["10C", "5D"], 16: ["10C", "6D"], 17: ["10C", "7D"], 18: ["10C", "8D"], 19: ["10C", "9D"],
}
SOFT = {13: ["AC", "2D"], 14: ["AC", "3D"], 15: ["AC", "4D"], 16: ["AC", "5D"], 17: ["AC", "6D"],
        18: ["AC", "7D"], 19: ["AC", "8D"], 20: ["AC", "9D"]}
PAIRS = {"2": ["2C", "2D"], "3": ["3C", "3D"], "4": ["4C", "4D"], "6": ["6C", "6D"], "7": ["7C", "7D"],
         "8": ["8C", "8D"], "9": ["9C", "9D"], "A": ["AC", "AD"]}


def _hard(rows):
    """Filas de duras: «5-8» se expande a 5, 6, 7 y 8."""
    out = {}
    for label, moves in rows.items():
        lo, _, hi = label.partition("-")
        for total in range(int(lo), int(hi or lo) + 1):
            if HARD.get(total):
                out[total] = moves.split()
    return out


def _rows(rows):
    return {k: v.split() for k, v in rows.items()}


#                  2  3  4  5  6  7  8  9  10 A
MULTI_S17 = {
    "hard": _hard({
        "5-8": "H H H H H H H H H H",
        "9": "H Dh Dh Dh Dh H H H H H",
        "10": "Dh Dh Dh Dh Dh Dh Dh Dh H H",
        "11": "Dh Dh Dh Dh Dh Dh Dh Dh Dh H",
        "12": "H H S S S H H H H H",
        "13-14": "S S S S S H H H H H",
        "15": "S S S S S H H H Rh H",
        "16": "S S S S S H H Rh Rh Rh",
        "17-19": "S S S S S S S S S S",
    }),
    "soft": _rows({
        13: "H H H Dh Dh H H H H H",
        14: "H H H Dh Dh H H H H H",
        15: "H H Dh Dh Dh H H H H H",
        16: "H H Dh Dh Dh H H H H H",
        17: "H Dh Dh Dh Dh H H H H H",
        18: "S Ds Ds Ds Ds S S H H H",
        19: "S S S S S S S S S S",
        20: "S S S S S S S S S S",
    }),
    "pairs": _rows({
        "2": "Ph Ph P P P P H H H H",
        "3": "Ph Ph P P P P H H H H",
        "4": "H H H Ph Ph H H H H H",
        "6": "Ph P P P P H H H H H",
        "7": "P P P P P P H H H H",
        "8": "P P P P P P P P P P",
        "9": "P P P P P S P P S S",
        "A": "P P P P P P P P P P",
    }),
}

MULTI_H17 = {
    "hard": {**MULTI_S17["hard"], **_hard({
        "11": "Dh Dh Dh Dh Dh Dh Dh Dh Dh Dh",
        "15": "S S S S S H H H Rh Rh",
        "17": "S S S S S S S S S Rs",
    })},
    "soft": {**MULTI_S17["soft"], **_rows({
        18: "Ds Ds Ds Ds Ds S S H H H",
        19: "S S S S Ds S S S S S",
    })},
    "pairs": {**MULTI_S17["pairs"], **_rows({
        "8": "P P P P P P P P P Rp",
    })},
}

ONE_S17 = {
    "hard": _hard({
        "5-7": "H H H H H H H H H H",
        "8": "H H H Dh Dh H H H H H",
        "9": "Dh Dh Dh Dh Dh H H H H H",
        "10": "Dh Dh Dh Dh Dh Dh Dh Dh H H",
        "11": "Dh Dh Dh Dh Dh Dh Dh Dh Dh Dh",
        "12": "H H S S S H H H H H",
        "13-15": "S S S S S H H H H H",
        "16": "S S S S S H H H Rh Rh",
        "17-19": "S S S S S S S S S S",
    }),
    "soft": _rows({
        13: "H H Dh Dh Dh H H H H H",
        14: "H H Dh Dh Dh H H H H H",
        15: "H H Dh Dh Dh H H H H H",
        16: "H H Dh Dh Dh H H H H H",
        17: "Dh Dh Dh Dh Dh H H H H H",
        18: "S Ds Ds Ds Ds S S H H S",
        19: "S S S S Ds S S S S S",
        20: "S S S S S S S S S S",
    }),
    "pairs": _rows({
        "2": "Ph P P P P P H H H H",
        "3": "Ph Ph P P P P Ph H H H",
        "4": "H H Ph Pd Pd H H H H H",
        "6": "P P P P P Ph H H H H",
        "7": "P P P P P P Ph H Rs H",
        "8": "P P P P P P P P P P",
        "9": "P P P P P S P P S S",
        "A": "P P P P P P P P P P",
    }),
}

ONE_H17 = {
    "hard": {**ONE_S17["hard"], **_hard({
        "15": "S S S S S H H H H Rh",
        "17": "S S S S S S S S S Rs",
    })},
    "soft": {**ONE_S17["soft"], **_rows({
        18: "S Ds Ds Ds Ds S S H H H",
    })},
    "pairs": {**ONE_S17["pairs"], **_rows({
        "7": "P P P P P P Ph H Rs Rh",
        "9": "P P P P P S P P S Ps",
    })},
}

TWO_S17 = {
    "hard": _hard({
        "5-8": "H H H H H H H H H H",
        "9": "Dh Dh Dh Dh Dh H H H H H",
        "10": "Dh Dh Dh Dh Dh Dh Dh Dh H H",
        "11": "Dh Dh Dh Dh Dh Dh Dh Dh Dh Dh",
        "12": "H H S S S H H H H H",
        "13-14": "S S S S S H H H H H",
        "15": "S S S S S H H H Rh H",
        "16": "S S S S S H H H Rh Rh",
        "17-19": "S S S S S S S S S S",
    }),
    "soft": _rows({
        13: "H H H Dh Dh H H H H H",
        14: "H H H Dh Dh H H H H H",
        15: "H H Dh Dh Dh H H H H H",
        16: "H H Dh Dh Dh H H H H H",
        17: "H Dh Dh Dh Dh H H H H H",
        18: "S Ds Ds Ds Ds S S H H H",
        19: "S S S S S S S S S S",
        20: "S S S S S S S S S S",
    }),
    "pairs": _rows({
        "2": "Ph Ph P P P P H H H H",
        "3": "Ph Ph P P P P H H H H",
        "4": "H H H Ph Ph H H H H H",
        "6": "P P P P P Ph H H H H",
        "7": "P P P P P P Ph H H H",
        "8": "P P P P P P P P P P",
        "9": "P P P P P S P P S S",
        "A": "P P P P P P P P P P",
    }),
}

TWO_H17 = {
    "hard": {**TWO_S17["hard"], **_hard({
        "15": "S S S S S H H H Rh Rh",
        "17": "S S S S S S S S S Rs",
    })},
    "soft": {**TWO_S17["soft"], **_rows({
        14: "H H Dh Dh Dh H H H H H",
        18: "Ds Ds Ds Ds Ds S S H H H",
        19: "S S S S Ds S S S S S",
    })},
    "pairs": {**TWO_S17["pairs"], **_rows({
        "8": "P P P P P P P P P Rpn",
    })},
}

TABLES = {
    (1, False): ONE_S17, (1, True): ONE_H17,
    (2, False): TWO_S17, (2, True): TWO_H17,
    (6, False): MULTI_S17, (6, True): MULTI_H17,
}


def expected(code, *, das, surrender, can_double=True, can_split=True):
    """Lo que significa cada código de Wizard of Odds con las reglas dadas."""
    double_or = lambda other: "double" if can_double else other  # noqa: E731
    return {
        "H": "hit",
        "S": "stand",
        "Dh": double_or("hit"),
        "Ds": double_or("stand"),
        "P": "split",
        "Ph": "split" if das else "hit",
        "Pd": "split" if das else double_or("hit"),
        "Ps": "split" if das else "stand",
        "Rh": "surrender" if surrender else "hit",
        "Rs": "surrender" if surrender else "stand",
        "Rp": "surrender" if surrender else "split",
        "Rpn": "surrender" if surrender and not das else "split",
    }[code]


def legal_for(cards, surrender):
    legal = ["hit", "stand", "double"]
    if cards[0][:-1] == cards[1][:-1] or all(c[:-1] in ("10", "J", "Q", "K") for c in cards):
        legal.append("split")
    if surrender:
        legal.append("surrender")
    return legal


def rules(decks=6, h17=False, das=True, surrender=True, **kw):
    # `surrender` dice si se puede rendir (con rendición temprana, la de la mesa por defecto).
    mode = surrender if isinstance(surrender, str) else ("early" if surrender else "none")
    return TableRules(decks=decks, dealer_hits_soft_17=h17, double_after_split=das, surrender=mode, **kw)


def mismatches(table, decks, h17, das, surrender):
    r = rules(decks, h17, das, surrender)
    wrong = []
    for kind, examples in (("hard", HARD), ("soft", SOFT), ("pairs", PAIRS)):
        for key, moves in table[kind].items():
            cards = examples[key]
            for up, code in zip(UPCARDS, moves):
                want = expected(code, das=das, surrender=surrender)
                got = correct_action(cards, up, r, legal_for(cards, surrender))
                if got != want:
                    wrong.append(f"{kind} {key} contra {up[:-1]} ({code}): {got} en vez de {want}")
    return wrong


@pytest.mark.parametrize("surrender", [True, False], ids=["rendición", "sin rendición"])
@pytest.mark.parametrize("das", [True, False], ids=["DAS", "sin DAS"])
@pytest.mark.parametrize("decks, h17", list(TABLES), ids=lambda v: str(v))
def test_tabla_completa(decks, h17, das, surrender):
    """Tras mirar la banca (rendición tardía), cada casilla coincide con Wizard of Odds."""
    assert mismatches(TABLES[(decks, h17)], decks, h17, das, surrender) == []


@pytest.mark.parametrize("decks", [3, 4, 5, 7, 8])
def test_de_3_a_8_barajas_se_usa_la_tabla_de_varias_barajas(decks):
    assert mismatches(MULTI_S17, decks, False, True, True) == []
    assert mismatches(MULTI_H17, decks, True, True, True) == []


class TestReglasQueCambianLaJugada:
    def test_una_baraja_dobla_9_contra_2_y_seis_no(self):
        assert correct_action(["4C", "5D"], "2S", rules(decks=1), ["hit", "stand", "double"]) == "double"
        assert correct_action(["4C", "5D"], "2S", rules(decks=6), ["hit", "stand", "double"]) == "hit"

    def test_h17_dobla_11_contra_as(self):
        legal = ["hit", "stand", "double"]
        assert correct_action(["5C", "6D"], "AS", rules(h17=False), legal) == "hit"
        assert correct_action(["5C", "6D"], "AS", rules(h17=True), legal) == "double"

    def test_sin_das_no_se_dividen_los_4(self):
        legal = ["hit", "stand", "double", "split"]
        assert correct_action(["4C", "4D"], "5S", rules(das=True), legal) == "split"
        assert correct_action(["4C", "4D"], "5S", rules(das=False), legal) == "hit"

    def test_las_parejas_de_figuras_se_plantan(self):
        legal = ["hit", "stand", "double", "split"]
        assert correct_action(["KC", "QD"], "6S", rules(), legal) == "stand"

    def test_la_pareja_de_5_se_juega_como_10_duro(self):
        legal = ["hit", "stand", "double", "split"]
        assert correct_action(["5C", "5D"], "9S", rules(), legal) == "double"


class TestCuandoNoSePuede:
    def test_doblar_con_tres_cartas_pasa_a_pedir(self):
        assert correct_action(["2C", "4D", "5H"], "6S", rules(), ["hit", "stand"]) == "hit"

    def test_doblar_o_plantarse_con_tres_cartas_pasa_a_plantarse(self):
        assert correct_action(["AC", "3D", "4H"], "3S", rules(), ["hit", "stand"]) == "stand"

    def test_rendirse_con_tres_cartas_pasa_a_pedir(self):
        assert correct_action(["10C", "2D", "4H"], "KS", rules(), ["hit", "stand"]) == "hit"

    def test_h17_17_contra_as_sin_rendicion_se_planta(self):
        assert correct_action(["10C", "7D"], "AS", rules(h17=True, surrender=False), ["hit", "stand", "double"]) == "stand"

    def test_sin_poder_dividir_la_pareja_se_juega_por_su_total(self):
        assert correct_action(["8C", "8D"], "6S", rules(), ["hit", "stand"]) == "stand"
        assert correct_action(["8C", "8D"], "10S", rules(), ["hit", "stand", "surrender"]) == "surrender"
        assert correct_action(["AC", "AD"], "6S", rules(), ["hit", "stand"]) == "hit"
        assert correct_action(["4C", "4D"], "5S", rules(decks=1), ["hit", "stand", "double"]) == "double"

    def test_manos_de_muchas_cartas(self):
        assert correct_action(["2C", "3D", "2H", "AS"], "5S", rules(), ["hit", "stand"]) == "stand"  # 18 blando
        assert correct_action(["2C", "2D", "2H", "AS"], "9S", rules(), ["hit", "stand"]) == "hit"  # 17 blando
        assert correct_action(["10C", "AD", "AH", "5S"], "6S", rules(), ["hit", "stand"]) == "stand"  # 17 duro


class TestRendicionTemprana:
    """Antes de que la banca mire, contra un 10 o un As se rinden más manos."""

    @pytest.mark.parametrize("cards", [["2C", "3D"], ["2C", "5D"], ["10C", "2D"], ["10C", "3D"],
                                       ["10C", "7D"], ["3C", "3D"], ["6C", "6D"], ["7C", "7D"], ["8C", "8D"]])
    @pytest.mark.parametrize("decks", [1, 2, 6])
    def test_contra_as(self, cards, decks):
        legal = legal_for(cards, True)
        assert correct_action(cards, "AS", rules(decks=decks), legal, early=True) == "surrender"

    @pytest.mark.parametrize("cards", [["4C", "4D"], ["5C", "6D"], ["10C", "8D"], ["AC", "6D"], ["AC", "AD"],
                                       ["9C", "9D"]])
    def test_contra_as_no(self, cards):
        assert correct_action(cards, "AS", rules(), legal_for(cards, True), early=True) != "surrender"

    def test_pareja_de_2_contra_as_solo_con_h17(self):
        legal = legal_for(["2C", "2D"], True)
        assert correct_action(["2C", "2D"], "AS", rules(h17=False), legal, early=True) != "surrender"
        assert correct_action(["2C", "2D"], "AS", rules(h17=True), legal, early=True) == "surrender"

    @pytest.mark.parametrize("cards", [["10C", "4D"], ["9C", "6D"], ["10C", "6D"], ["7C", "7D"], ["8C", "8D"]])
    def test_contra_10(self, cards):
        assert correct_action(cards, "KS", rules(), legal_for(cards, True), early=True) == "surrender"

    @pytest.mark.parametrize("cards", [["10C", "3D"], ["10C", "7D"], ["AC", "5D"]])
    def test_contra_10_no(self, cards):
        assert correct_action(cards, "KS", rules(), legal_for(cards, True), early=True) != "surrender"

    def test_excepciones_de_una_y_dos_barajas(self):
        legal = ["hit", "stand", "double", "surrender"]
        assert correct_action(["4C", "10D"], "KS", rules(decks=1), legal, early=True) == "hit"
        assert correct_action(["5C", "9D"], "KS", rules(decks=1), legal, early=True) == "hit"
        assert correct_action(["6C", "8D"], "KS", rules(decks=1), legal, early=True) == "surrender"
        assert correct_action(["4C", "10D"], "KS", rules(decks=2), legal, early=True) == "hit"
        assert correct_action(["5C", "9D"], "KS", rules(decks=2), legal, early=True) == "surrender"

    def test_8_8_contra_10_con_una_baraja_y_das_se_divide(self):
        legal = ["hit", "stand", "double", "split", "surrender"]
        assert correct_action(["8C", "8D"], "KS", rules(decks=1, das=True), legal, early=True) == "split"
        assert correct_action(["8C", "8D"], "KS", rules(decks=1, das=False), legal, early=True) == "surrender"

    def test_tardia_frente_a_temprana(self):
        legal = ["hit", "stand", "double", "surrender"]
        assert correct_action(["10C", "5D"], "AS", rules(), legal, early=True) == "surrender"
        assert correct_action(["10C", "5D"], "AS", rules(), legal, early=False) == "hit"

    def test_contra_9_no_hay_rendicion_temprana(self):
        legal = ["hit", "stand", "double", "surrender"]
        assert correct_action(["10C", "4D"], "9S", rules(), legal, early=True) == "hit"


def deal(player, dealer, then=(), **kw):
    cards = [player[0], dealer[0], player[1], dealer[1], *then]
    return Round(rules(**kw), Shoe(decks=6, cards=cards + ["2C"] * 20), Decimal("10"))


class TestEnLaRonda:
    def test_seguro_contra_as_nunca(self):
        r = deal(("10S", "KH"), ("AD", "7C"))
        assert r.phase == "insurance"
        assert basic_strategy(r) == "no_insurance"
        assert hand_action(r) == "stand"

    def test_rendirse_en_vez_de_seguro(self):
        r = deal(("10S", "6H"), ("AD", "7C"))
        assert basic_strategy(r) == "surrender"
        assert hand_action(r) == "surrender"

    def test_tras_el_seguro_la_rendicion_ya_es_tardia(self):
        r = deal(("10S", "5H"), ("AD", "7C"))
        assert basic_strategy(r) == "surrender"
        r.act("no_insurance")
        assert r.phase == "player"
        assert basic_strategy(r) == "hit"

    def test_sin_seguro_contra_as_tambien_es_temprana(self):
        r = deal(("10S", "5H"), ("AD", "7C"), insurance=False)
        assert r.phase == "player" and r.peek_pending
        assert basic_strategy(r) == "surrender"

    def test_contra_10_antes_de_mirar(self):
        r = deal(("10S", "4H"), ("KD", "7C"))
        assert basic_strategy(r) == "surrender"

    def test_tras_dividir_sin_das_no_se_dobla(self):
        r = deal(("9S", "9H"), ("6D", "10C"), then=("2C", "5D"), das=False)
        r.act("split")
        assert r.hands[0].cards == ["9S", "2C"]
        assert "double" not in r.legal_actions()
        assert basic_strategy(r) == "hit"

    def test_tras_dividir_con_das_se_dobla(self):
        r = deal(("9S", "9H"), ("6D", "10C"), then=("2C", "5D"), das=True)
        r.act("split")
        assert basic_strategy(r) == "double"

    def test_sin_mas_divisiones(self):
        r = deal(("8S", "8H"), ("6D", "10C"), max_splits=0)
        assert "split" not in r.legal_actions()
        assert basic_strategy(r) == "stand"

    def test_con_una_baraja(self):
        r = Round(rules(decks=1), Shoe(decks=1, cards=["AC", "6D", "8D", "10C", "2C", "3C"]), Decimal("10"))
        assert basic_strategy(r) == "double"  # A,8 contra 6 con una baraja

    def test_ronda_liquidada(self):
        r = deal(("10S", "7H"), ("9D", "KC"))
        r.act("stand")
        assert basic_strategy(r) is None


# Tabla de la academia (frontend/src/components/academy/StrategyTable.tsx): 6 barajas, S17, DAS y
# rendición temprana, con sus códigos (P pedir, Pl plantarse, D y Dp doblar, S separar y las R,
# rendirse). Tiene que decir lo mismo que el motor antes de que la banca mire.
ACADEMY_ACTIONS = {"P": "hit", "Pl": "stand", "D": "double", "Dp": "double", "S": "split",
                   "R": "surrender", "Rpl": "surrender", "RS": "surrender"}
ACADEMY = {
    "hard": {
        (5, 6, 7): "P P P P P P P P P R",
        (8,): "P P P P P P P P P P",
        (9,): "P D D D D P P P P P",
        (10,): "D D D D D D D D P P",
        (11,): "D D D D D D D D D P",
        (12,): "P P Pl Pl Pl P P P P R",
        (13,): "Pl Pl Pl Pl Pl P P P P R",
        (14,): "Pl Pl Pl Pl Pl P P P R R",
        (15,): "Pl Pl Pl Pl Pl P P P R R",
        (16,): "Pl Pl Pl Pl Pl P P R R R",
        (17,): "Pl Pl Pl Pl Pl Pl Pl Pl Pl Rpl",
        (18, 19): "Pl Pl Pl Pl Pl Pl Pl Pl Pl Pl",
    },
    "soft": {
        (13, 14): "P P P D D P P P P P",
        (15, 16): "P P D D D P P P P P",
        (17,): "P D D D D P P P P P",
        (18,): "Pl Dp Dp Dp Dp Pl Pl P P P",
        (19, 20): "Pl Pl Pl Pl Pl Pl Pl Pl Pl Pl",
    },
    "pairs": {
        ("2",): "S S S S S S P P P P",
        ("3",): "S S S S S S P P P R",
        ("4",): "P P P S S P P P P P",
        ("5",): "D D D D D D D D P P",
        ("6",): "S S S S S P P P P R",
        ("7",): "S S S S S S P P R R",
        ("8",): "S S S S S S S S RS RS",
        ("9",): "S S S S S Pl S S Pl Pl",
        ("10",): "Pl Pl Pl Pl Pl Pl Pl Pl Pl Pl",
        ("A",): "S S S S S S S S S S",
    },
}


def test_la_tabla_de_la_academia_es_la_del_motor_con_rendicion_temprana():
    examples = {"hard": HARD, "soft": SOFT, "pairs": {**PAIRS, "5": ["5C", "5D"], "10": ["10C", "KD"]}}
    wrong = []
    for kind, rows in ACADEMY.items():
        for keys, moves in rows.items():
            for key in keys:
                cards = examples[kind][key]
                for up, code in zip(UPCARDS, moves.split()):
                    got = correct_action(cards, up, rules(), legal_for(cards, True), early=True)
                    if got != ACADEMY_ACTIONS[code]:
                        wrong.append(f"{kind} {key} contra {up[:-1]}: {got} en vez de {code}")
    assert wrong == []
