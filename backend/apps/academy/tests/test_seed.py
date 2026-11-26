"""Comando `seed_academy`: carga el contenido de la academia (7 niveles y 29 lecciones)."""

from io import StringIO

import pytest
from django.core.management import call_command
from django.utils.text import slugify

from apps.academy.models import Lesson, Level

pytestmark = pytest.mark.django_db

# Estructura de la academia (maqueta ampliada a 7 niveles): nivel -> lecciones en orden.
EXPECTED = [
    (
        "Reglas del juego",
        [
            "El objetivo",
            "El valor de las cartas",
            "Cómo juega la banca",
            "Pedir y plantarse",
            "Doblar",
            "Separar",
            "Rendirse",
            "El seguro",
        ],
    ),
    (
        "Variantes del blackjack",
        [
            "El número de barajas",
            "S17 y H17: cuándo se planta la banca",
            "El pago del blackjack: 3:2 o 6:5",
            "Doblar, separar y rendirse según la mesa",
            "La carta oculta: blackjack americano y europeo",
            "Las reglas de esta mesa",
            "Probabilidades según el número de barajas",
        ],
    ),
    (
        "Estrategia básica",
        ["Qué es la estrategia básica", "Manos duras", "Manos blandas", "Pares: cuándo separar", "Cuándo rendirse"],
    ),
    ("Gestión del saldo", ["La unidad de apuesta", "La ventaja de la casa"]),
    ("Conteo Hi-Lo", ["Por qué funciona contar", "Los valores Hi-Lo", "El Running Count en la práctica"]),
    ("True Count y apuestas", ["Del Running al True Count", "La rampa de apuestas"]),
    ("Desviaciones", ["El seguro con TC +3", "16 contra 10"]),
]

# Contrato con el frontend: cada clave tiene un componente en components/academy/illustrations.tsx.
EXPECTED_ILLUSTRATIONS = {
    "El objetivo": "objective-hands",
    "El valor de las cartas": "card-values",
    "Cómo juega la banca": "dealer-flow",
    "Pedir y plantarse": "hit-stand",
    "Doblar": "double-down",
    "Separar": "split-pair",
    "Rendirse": "surrender",
    "El seguro": "insurance",
    "El número de barajas": "deck-count",
    "S17 y H17: cuándo se planta la banca": "soft-17",
    "El pago del blackjack: 3:2 o 6:5": "payout",
    "Doblar, separar y rendirse según la mesa": "table-options",
    "La carta oculta: blackjack americano y europeo": "hole-card",
    "Las reglas de esta mesa": "house-rules",
    "Probabilidades según el número de barajas": "deck-odds",
    "Qué es la estrategia básica": "strategy-grid",
    "Manos duras": "strategy-hard",
    "Manos blandas": "strategy-soft",
    "Pares: cuándo separar": "strategy-pairs",
    "Cuándo rendirse": "surrender-spots",
    "La unidad de apuesta": "bet-unit",
    "La ventaja de la casa": "house-edge",
    "Por qué funciona contar": "rich-shoe",
    "Los valores Hi-Lo": "hilo-values",
    "El Running Count en la práctica": "running-tally",
    "Del Running al True Count": "true-count",
    "La rampa de apuestas": "bet-ramp",
    "El seguro con TC +3": "insurance-tc3",
    "16 contra 10": "sixteen-vs-ten",
}

TOTAL_LESSONS = sum(len(lessons) for _, lessons in EXPECTED)  # 29

# Cada lección se explica con calma: al menos 3 bloques y 600 caracteres de texto.
MIN_BLOCKS = 3
MIN_CHARS = 600


def block_text(block):
    """Texto de un bloque del cuerpo: un párrafo (str) o una lista {"type": "list", "items": [...]}."""
    if isinstance(block, str):
        return block
    return " ".join(block["items"])


def hilo(rank):
    """Valor Hi-Lo calculado aquí, sin depender del código de la app."""
    if rank in {"2", "3", "4", "5", "6"}:
        return 1
    if rank in {"7", "8", "9"}:
        return 0
    assert rank in {"10", "J", "Q", "K", "A"}, f"carta desconocida: {rank}"
    return -1


def seed():
    out = StringIO()
    call_command("seed_academy", stdout=out)
    return out.getvalue()


def test_crea_siete_niveles_y_veintinueve_lecciones():
    seed()
    assert Level.objects.count() == 7
    assert Lesson.objects.count() == TOTAL_LESSONS == 29


def test_niveles_y_lecciones_siguen_el_temario_en_orden():
    seed()
    actual = [
        (level.title, [lesson.title for lesson in level.lessons.order_by("order")])
        for level in Level.objects.order_by("number")
    ]
    assert actual == EXPECTED
    assert [lv.number for lv in Level.objects.order_by("number")] == [1, 2, 3, 4, 5, 6, 7]


def test_el_orden_de_las_lecciones_es_consecutivo_en_cada_nivel():
    seed()
    for level in Level.objects.all():
        orders = list(level.lessons.order_by("order").values_list("order", flat=True))
        assert orders == list(range(1, len(orders) + 1)), level.title


def test_cada_leccion_tiene_minutos_e_ilustracion():
    seed()
    for lesson in Lesson.objects.all():
        assert lesson.reading_minutes >= 1
        assert lesson.illustration == EXPECTED_ILLUSTRATIONS[lesson.title]


def test_los_bloques_del_cuerpo_son_parrafos_o_listas_validas():
    seed()
    for lesson in Lesson.objects.all():
        for block in lesson.body:
            if isinstance(block, str):
                assert block.strip(), lesson.title
            else:
                assert set(block) == {"type", "items"}, lesson.title
                assert block["type"] == "list", lesson.title
                assert len(block["items"]) >= 2, lesson.title
                assert all(isinstance(i, str) and i.strip() for i in block["items"]), lesson.title


def test_cada_leccion_se_explica_con_detalle():
    seed()
    for lesson in Lesson.objects.all():
        assert len(lesson.body) >= MIN_BLOCKS, lesson.title
        assert isinstance(lesson.body[0], str), f"{lesson.title}: debe empezar con un párrafo"
        chars = sum(len(block_text(b)) for b in lesson.body)
        assert chars >= MIN_CHARS, f"{lesson.title}: {chars} caracteres"


def test_slugs_validos_y_unicos():
    seed()
    slugs = [*Level.objects.values_list("slug", flat=True), *Lesson.objects.values_list("slug", flat=True)]
    for slug in slugs:
        assert slug == slugify(slug)
    lesson_slugs = list(Lesson.objects.values_list("slug", flat=True))
    assert len(set(lesson_slugs)) == TOTAL_LESSONS


def test_solo_los_valores_hilo_tiene_test():
    seed()
    with_quiz = [ls.title for ls in Lesson.objects.exclude(quiz=None)]
    assert with_quiz == ["Los valores Hi-Lo"]


def test_el_test_hilo_es_coherente_y_su_respuesta_es_correcta():
    seed()
    quiz = Lesson.objects.get(title="Los valores Hi-Lo").quiz

    assert quiz["cards"] == ["K", "4", "7", "2", "A", "5"]
    assert quiz["question"].strip()
    assert quiz["answer"] == sum(hilo(c) for c in quiz["cards"]) == 1
    assert quiz["answer"] in quiz["options"]
    assert len(set(quiz["options"])) == len(quiz["options"]) >= 2
    assert all(isinstance(o, int) for o in quiz["options"])
    assert quiz["explanation_ok"].strip()
    assert quiz["explanation_ko"].strip()


def test_ejecutarlo_dos_veces_no_duplica_nada():
    seed()
    seed()
    assert Level.objects.count() == 7
    assert Lesson.objects.count() == TOTAL_LESSONS


def test_volver_a_ejecutarlo_restaura_el_contenido_editado():
    seed()
    lesson = Lesson.objects.get(title="El objetivo")
    lesson.title = "Título cambiado a mano"
    lesson.body = []
    lesson.save()

    seed()
    lesson.refresh_from_db()
    assert lesson.title == "El objetivo"
    assert lesson.body
    assert Lesson.objects.count() == TOTAL_LESSONS


def test_informa_de_lo_cargado():
    assert "7 niveles y 29 lecciones" in seed()


def test_borra_lo_que_ya_no_esta_en_el_contenido():
    # Una BD con el temario antiguo: lecciones y niveles que el contenido nuevo ya no tiene.
    seed()
    Lesson.objects.create(
        level=Level.objects.get(number=1), order=99, slug="leccion-retirada", title="Lección retirada", reading_minutes=5
    )
    Level.objects.create(number=99, slug="nivel-retirado", title="Nivel retirado")

    seed()

    assert not Lesson.objects.filter(slug="leccion-retirada").exists()
    assert not Level.objects.filter(slug="nivel-retirado").exists()
    assert Lesson.objects.count() == TOTAL_LESSONS
    assert Level.objects.count() == 7
