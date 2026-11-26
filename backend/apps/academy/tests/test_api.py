"""API de la academia: índice de niveles y detalle de lección. Es pública (contenido abierto)."""

from io import StringIO

import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.academy.content import LEVELS as LEVELS_CONTENT
from apps.academy.models import Lesson, Level

pytestmark = pytest.mark.django_db

LEVELS = "/api/academy/levels/"


def lesson_url(slug):
    return f"/api/academy/lessons/{slug}/"


@pytest.fixture
def client():
    return APIClient()


def make_level(number, title=None):
    return Level.objects.create(number=number, title=title or f"Nivel {number}", slug=f"nivel-{number}")


def make_lesson(level, order, **kwargs):
    kwargs.setdefault("title", f"Lección {level.number}.{order}")
    kwargs.setdefault("slug", f"leccion-{level.number}-{order}")
    kwargs.setdefault("reading_minutes", 3)
    kwargs.setdefault("body", [f"Párrafo de {level.number}.{order}."])
    return Lesson.objects.create(level=level, order=order, **kwargs)


@pytest.fixture
def academy():
    """Dos niveles con lecciones, creados desordenados a propósito."""
    n2 = make_level(2, "Estrategia básica")
    n1 = make_level(1, "Reglas del juego")
    make_lesson(n2, 1)
    make_lesson(n1, 2)
    make_lesson(n1, 1)
    make_lesson(n2, 2)
    return n1, n2


# ------------------------------------------------------------------ índice


class TestLevelIndex:
    def test_es_accesible_sin_sesion(self, client, academy):
        assert client.get(LEVELS).status_code == 200

    def test_tambien_con_sesion(self, client, user, academy):
        client.force_authenticate(user)
        assert client.get(LEVELS).status_code == 200

    def test_niveles_y_lecciones_salen_ordenados(self, client, academy):
        data = client.get(LEVELS).json()

        assert [lv["number"] for lv in data] == [1, 2]
        assert data[0]["title"] == "Reglas del juego"
        assert data[0]["slug"] == "nivel-1"
        assert [ls["slug"] for ls in data[0]["lessons"]] == ["leccion-1-1", "leccion-1-2"]
        assert [ls["slug"] for ls in data[1]["lessons"]] == ["leccion-2-1", "leccion-2-2"]

    def test_cada_leccion_del_indice_trae_solo_el_resumen(self, client, academy):
        lesson = client.get(LEVELS).json()[0]["lessons"][0]
        assert lesson == {"slug": "leccion-1-1", "title": "Lección 1.1", "order": 1, "reading_minutes": 3}

    def test_un_nivel_sin_lecciones_aparece_con_la_lista_vacia(self, client):
        make_level(1)
        assert client.get(LEVELS).json() == [
            {"number": 1, "title": "Nivel 1", "slug": "nivel-1", "lessons": []}
        ]

    def test_sin_contenido_devuelve_lista_vacia(self, client):
        response = client.get(LEVELS)
        assert response.status_code == 200
        assert response.json() == []

    def test_numero_de_consultas_no_crece_con_los_niveles(self, client, django_assert_max_num_queries):
        for n in range(1, 7):
            level = make_level(n)
            for order in (1, 2, 3):
                make_lesson(level, order)
        with django_assert_max_num_queries(3):
            assert len(client.get(LEVELS).json()) == 6

    def test_con_el_contenido_real_devuelve_todo_el_temario(self, client):
        call_command("seed_academy", stdout=StringIO())
        data = client.get(LEVELS).json()
        assert len(data) == len(LEVELS_CONTENT)
        assert sum(len(lv["lessons"]) for lv in data) == sum(len(lv["lessons"]) for lv in LEVELS_CONTENT)

    def test_no_admite_escritura(self, client, user):
        client.force_authenticate(user)
        assert client.post(LEVELS, {"number": 9, "title": "x", "slug": "x"}, format="json").status_code == 405
        assert Level.objects.count() == 0


# ----------------------------------------------------------------- detalle


class TestLessonDetail:
    def test_el_cuerpo_admite_parrafos_y_listas(self, client):
        body = ["Párrafo.", {"type": "list", "items": ["Uno.", "Dos."]}]
        make_lesson(make_level(1), 1, body=body)
        assert client.get(lesson_url("leccion-1-1")).json()["body"] == body

    def test_devuelve_la_leccion_completa(self, client):
        level = make_level(4, "Conteo Hi-Lo")
        quiz = {
            "question": "¿Cuál es el Running Count?",
            "cards": ["K", "4"],
            "options": [-1, 0, 1],
            "answer": 0,
            "explanation_ok": "Bien.",
            "explanation_ko": "Casi.",
        }
        make_lesson(
            level,
            1,
            slug="los-valores-hi-lo",
            title="Los valores Hi-Lo",
            reading_minutes=8,
            body=["Uno.", "Dos."],
            illustration="hilo-values",
            quiz=quiz,
        )

        response = client.get(lesson_url("los-valores-hi-lo"))

        assert response.status_code == 200
        assert response.json() == {
            "slug": "los-valores-hi-lo",
            "title": "Los valores Hi-Lo",
            "order": 1,
            "reading_minutes": 8,
            "body": ["Uno.", "Dos."],
            "illustration": "hilo-values",
            "quiz": quiz,
            "level": {"number": 4, "title": "Conteo Hi-Lo", "slug": "nivel-4"},
            "previous": None,
            "next": None,
        }

    def test_es_accesible_sin_sesion(self, client, academy):
        assert client.get(lesson_url("leccion-1-1")).status_code == 200

    def test_la_primera_leccion_no_tiene_anterior(self, client, academy):
        data = client.get(lesson_url("leccion-1-1")).json()
        assert data["previous"] is None
        assert data["next"] == {"slug": "leccion-1-2", "title": "Lección 1.2"}

    def test_la_ultima_leccion_no_tiene_siguiente(self, client, academy):
        data = client.get(lesson_url("leccion-2-2")).json()
        assert data["previous"] == {"slug": "leccion-2-1", "title": "Lección 2.1"}
        assert data["next"] is None

    def test_siguiente_y_anterior_saltan_de_nivel(self, client, academy):
        last_of_1 = client.get(lesson_url("leccion-1-2")).json()
        first_of_2 = client.get(lesson_url("leccion-2-1")).json()

        assert last_of_1["next"] == {"slug": "leccion-2-1", "title": "Lección 2.1"}
        assert first_of_2["previous"] == {"slug": "leccion-1-2", "title": "Lección 1.2"}

    def test_el_orden_global_respeta_huecos_en_la_numeracion(self, client):
        # Niveles 1 y 3 (sin nivel 2) y órdenes no consecutivos: manda el orden, no la aritmética.
        n3 = make_level(3)
        n1 = make_level(1)
        make_lesson(n1, 5)
        make_lesson(n3, 2)
        make_lesson(n1, 1)

        data = client.get(lesson_url("leccion-1-5")).json()
        assert data["previous"]["slug"] == "leccion-1-1"
        assert data["next"]["slug"] == "leccion-3-2"

    def test_leccion_sin_test_devuelve_quiz_nulo(self, client, academy):
        assert client.get(lesson_url("leccion-1-1")).json()["quiz"] is None

    def test_slug_inexistente_da_404_en_espanol(self, client, academy):
        response = client.get(lesson_url("no-existe"))
        assert response.status_code == 404
        assert response.json() == {"detail": "No encontrado."}

    def test_no_admite_escritura(self, client, user, academy):
        client.force_authenticate(user)
        assert client.post(lesson_url("leccion-1-1"), {}, format="json").status_code == 405
        assert client.delete(lesson_url("leccion-1-1")).status_code == 405
        assert Lesson.objects.count() == 4
