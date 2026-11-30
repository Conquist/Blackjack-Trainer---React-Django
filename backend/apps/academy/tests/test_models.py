import pytest
from django.db import DataError, IntegrityError, transaction
from django.db.models import ProtectedError

from apps.academy.models import Lesson, Level

pytestmark = pytest.mark.django_db


def assert_integrity_error(fn):
    # Un CHECK incumplido da IntegrityError; PostgreSQL rechaza antes un texto demasiado largo
    # con DataError (SQLite no limita la longitud). En los dos casos la BD no guarda el dato.
    with pytest.raises((IntegrityError, DataError)), transaction.atomic():
        fn()


def make_level(number=1, **kwargs):
    kwargs.setdefault("title", f"Nivel {number}")
    kwargs.setdefault("slug", f"nivel-{number}")
    return Level.objects.create(number=number, **kwargs)


def make_lesson(level, order=1, **kwargs):
    kwargs.setdefault("title", f"Lección {level.number}.{order}")
    kwargs.setdefault("slug", f"leccion-{level.number}-{order}")
    kwargs.setdefault("reading_minutes", 4)
    return Lesson.objects.create(level=level, order=order, **kwargs)


class TestLevel:
    def test_numero_de_nivel_repetido_no_se_puede_guardar(self):
        make_level(1)
        assert_integrity_error(lambda: make_level(1, slug="otro-slug"))

    def test_slug_de_nivel_repetido_no_se_puede_guardar(self):
        make_level(1, slug="reglas")
        assert_integrity_error(lambda: make_level(2, slug="reglas"))

    def test_numero_de_nivel_cero_no_se_puede_guardar(self):
        assert_integrity_error(lambda: make_level(0))

    def test_niveles_salen_ordenados_por_numero(self):
        make_level(3)
        make_level(1)
        make_level(2)
        assert [lv.number for lv in Level.objects.all()] == [1, 2, 3]


class TestLesson:
    def test_valores_por_defecto(self):
        lesson = make_lesson(make_level())
        lesson.refresh_from_db()
        assert lesson.body == []
        assert lesson.illustration == ""
        assert lesson.quiz is None

    def test_guarda_parrafos_y_quiz_como_json(self):
        quiz = {"question": "¿RC?", "options": ["-1", "0", "+1"], "answer": "+1"}
        lesson = make_lesson(make_level(), body=["Uno.", "Dos."], quiz=quiz)
        lesson.refresh_from_db()
        assert lesson.body == ["Uno.", "Dos."]
        assert lesson.quiz == quiz

    def test_orden_repetido_en_el_mismo_nivel_no_se_puede_guardar(self):
        level = make_level()
        make_lesson(level, order=1)
        assert_integrity_error(lambda: make_lesson(level, order=1, slug="otra"))

    def test_mismo_orden_en_otro_nivel_si_se_permite(self):
        make_lesson(make_level(1), order=1)
        make_lesson(make_level(2), order=1)
        assert Lesson.objects.count() == 2

    def test_slug_de_leccion_repetido_no_se_puede_guardar(self):
        make_lesson(make_level(1), slug="hilo")
        assert_integrity_error(lambda: make_lesson(make_level(2), slug="hilo"))

    def test_minutos_de_lectura_cero_no_se_puede_guardar(self):
        level = make_level()
        assert_integrity_error(lambda: make_lesson(level, reading_minutes=0))

    def test_orden_cero_no_se_puede_guardar(self):
        level = make_level()
        assert_integrity_error(lambda: make_lesson(level, order=0))

    def test_no_se_puede_borrar_un_nivel_con_lecciones(self):
        level = make_level()
        make_lesson(level)
        with pytest.raises(ProtectedError):
            level.delete()

    def test_lecciones_salen_ordenadas_por_nivel_y_orden(self):
        n2 = make_level(2)
        n1 = make_level(1)
        make_lesson(n2, order=1)
        make_lesson(n1, order=2)
        make_lesson(n1, order=1)
        assert [(ls.level.number, ls.order) for ls in Lesson.objects.all()] == [
            (1, 1),
            (1, 2),
            (2, 1),
        ]
        assert [ls.order for ls in n1.lessons.all()] == [1, 2]
