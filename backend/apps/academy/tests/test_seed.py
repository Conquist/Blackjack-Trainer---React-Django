"""Comando `seed_academy`: carga el contenido de la academia (6 niveles y 15 lecciones de la maqueta)."""

from io import StringIO

import pytest
from django.core.management import call_command
from django.utils.text import slugify

from apps.academy.models import Lesson, Level

pytestmark = pytest.mark.django_db

# Estructura de la maqueta (docs/maqueta/): nivel -> lecciones en orden.
EXPECTED = [
    ("Reglas del juego", ["El objetivo", "El valor de las cartas", "Cómo juega la banca"]),
    ("Estrategia básica", ["Qué es la estrategia básica", "Doblar y dividir", "Rendirse"]),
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
    "Qué es la estrategia básica": "strategy-grid",
    "Doblar y dividir": "double-split",
    "Rendirse": "surrender",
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


def test_crea_seis_niveles_y_quince_lecciones():
    seed()
    assert Level.objects.count() == 6
    assert Lesson.objects.count() == 15


def test_niveles_y_lecciones_siguen_la_maqueta_en_orden():
    seed()
    actual = [
        (level.title, [lesson.title for lesson in level.lessons.order_by("order")])
        for level in Level.objects.order_by("number")
    ]
    assert actual == EXPECTED
    assert [lv.number for lv in Level.objects.order_by("number")] == [1, 2, 3, 4, 5, 6]


def test_el_orden_de_las_lecciones_es_consecutivo_en_cada_nivel():
    seed()
    for level in Level.objects.all():
        orders = list(level.lessons.order_by("order").values_list("order", flat=True))
        assert orders == list(range(1, len(orders) + 1)), level.title


def test_cada_leccion_tiene_texto_minutos_e_ilustracion():
    seed()
    for lesson in Lesson.objects.all():
        assert len(lesson.body) >= 1, lesson.title
        assert all(isinstance(p, str) and p.strip() for p in lesson.body), lesson.title
        assert lesson.reading_minutes >= 1
        assert lesson.illustration == EXPECTED_ILLUSTRATIONS[lesson.title]


def test_slugs_validos_y_unicos():
    seed()
    slugs = [*Level.objects.values_list("slug", flat=True), *Lesson.objects.values_list("slug", flat=True)]
    for slug in slugs:
        assert slug == slugify(slug)
    lesson_slugs = list(Lesson.objects.values_list("slug", flat=True))
    assert len(set(lesson_slugs)) == 15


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
    assert Level.objects.count() == 6
    assert Lesson.objects.count() == 15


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
    assert Lesson.objects.count() == 15


def test_informa_de_lo_cargado():
    assert "6 niveles y 15 lecciones" in seed()
