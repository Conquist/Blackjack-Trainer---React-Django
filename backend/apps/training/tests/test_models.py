import pytest
from django.db import DataError, IntegrityError, transaction

from apps.training.models import TrainingAttempt, TrainingSession

pytestmark = pytest.mark.django_db


def assert_integrity_error(fn):
    # Un CHECK incumplido da IntegrityError; PostgreSQL rechaza antes un texto demasiado largo
    # con DataError (SQLite no limita la longitud). En los dos casos la BD no guarda el dato.
    with pytest.raises((IntegrityError, DataError)), transaction.atomic():
        fn()


@pytest.fixture
def session(user):
    return TrainingSession.objects.create(user=user, mode="running_count")


def make_attempt(session, **kwargs):
    data = dict(
        order=1,
        prompt={"cards": ["K", "4", "7"]},
        expected_answer="0",
        user_answer="0",
        is_correct=True,
        response_ms=2300,
    )
    data.update(kwargs)
    return TrainingAttempt.objects.create(session=session, **data)


class TestTrainingSession:
    def test_modos_disponibles(self):
        assert set(TrainingSession.Mode.values) == {
            "running_count", "true_count", "basic_strategy",
        }

    def test_valores_por_defecto(self, session):
        session.refresh_from_db()
        assert session.settings == {}
        assert session.started_at is not None
        assert session.finished_at is None

    def test_modo_invalido_no_se_puede_guardar(self, user):
        assert_integrity_error(
            lambda: TrainingSession.objects.create(user=user, mode="velocidad")
        )


class TestTrainingAttempt:
    def test_intento_valido_guarda_acierto_y_tiempo(self, session):
        a = make_attempt(session)
        a.refresh_from_db()
        assert a.is_correct is True
        assert a.response_ms == 2300
        assert a.prompt == {"cards": ["K", "4", "7"]}
        assert a.created_at is not None

    def test_orden_repetido_en_la_misma_sesion_no_se_puede_guardar(self, session):
        make_attempt(session, order=1)
        assert_integrity_error(lambda: make_attempt(session, order=1))

    def test_orden_cero_no_se_puede_guardar(self, session):
        assert_integrity_error(lambda: make_attempt(session, order=0))

    def test_tiempo_negativo_no_se_puede_guardar(self, session):
        assert_integrity_error(lambda: make_attempt(session, response_ms=-1))

    def test_tiempo_cero_se_permite(self, session):
        make_attempt(session, response_ms=0)

    def test_intentos_salen_ordenados(self, session):
        make_attempt(session, order=2)
        make_attempt(session, order=1)
        assert [a.order for a in session.attempts.all()] == [1, 2]

    def test_borrar_usuario_borra_sesiones_e_intentos(self, user, session):
        make_attempt(session)
        user.delete()
        assert TrainingSession.objects.count() == 0
        assert TrainingAttempt.objects.count() == 0
