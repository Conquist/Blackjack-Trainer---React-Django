"""Progresar: estadísticas de los ejercicios de Entrenar.

Se calculan al vuelo desde las sesiones (tandas) y los intentos guardados:
- Running Count: % de aciertos en cada velocidad de Entrenar (1,6 s, 1,2 s y 0,7 s). Cada tanda cuenta en la
  más cercana a su `speed_ms` (justo en medio, en la más lenta): lenta, 1.400 ms o más; media, 950-1.399;
  rápida, menos de 950.
- True Count: tiempo medio de respuesta de todos los intentos.
- Estrategia básica: % de aciertos.
- Las 10 últimas tandas con intentos de cada ejercicio, de la más antigua a la más reciente, para la gráfica.
"""

import datetime as dt
import itertools

import pytest
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.test import APIClient

from apps.training.models import TrainingAttempt, TrainingSession

URL = "/api/progress/training/"
OK, KO = True, False
BASE = timezone.make_aware(dt.datetime(2026, 11, 1, 12, 0))
SETTINGS = {
    "running_count": {"cards": 12, "speed_ms": 1200},
    "true_count": {"decks": 6},
    "basic_strategy": {"decks": 6, "dealer_hits_soft_17": False, "double_after_split": True, "surrender": True},
}
_minutes = itertools.count()


def tanda(user, mode, results, ms=1000, speed_ms=None, at=None):
    """Crea una sesión con un intento por resultado (OK o KO). `ms` es el tiempo de cada intento o una lista."""
    settings = dict(SETTINGS[mode])
    if speed_ms is not None:
        settings["speed_ms"] = speed_ms
    session = TrainingSession.objects.create(user=user, mode=mode, settings=settings)
    # Cada tanda nueva empieza después de la anterior, salvo que se diga otra cosa.
    started_at = at or BASE + dt.timedelta(minutes=next(_minutes))
    TrainingSession.objects.filter(pk=session.pk).update(started_at=started_at)
    times = ms if isinstance(ms, list) else [ms] * len(results)
    for order, (ok, response_ms) in enumerate(zip(results, times, strict=True), start=1):
        TrainingAttempt.objects.create(
            session=session,
            order=order,
            prompt={},
            expected_answer="1",
            user_answer="1" if ok else "0",
            is_correct=ok,
            response_ms=response_ms,
        )
    session.refresh_from_db()
    return session


def no_stats():
    return {"attempts": 0, "correct": 0, "accuracy": None, "avg_response_ms": None}


EMPTY = {
    "running_count": {
        **no_stats(),
        "by_speed": [{"speed": speed, **no_stats()} for speed in ("slow", "medium", "fast")],
        "recent_sessions": [],
    },
    "true_count": {**no_stats(), "recent_sessions": []},
    "basic_strategy": {**no_stats(), "recent_sessions": []},
}


@pytest.fixture
def client(user):
    c = APIClient()
    c.force_login(user)
    return c


def progress(client):
    r = client.get(URL)
    assert r.status_code == 200, r.content
    return r.json()


def by_speed(data):
    return {s["speed"]: s for s in data["running_count"]["by_speed"]}


class TestSinSesion:
    def test_401(self, db):
        assert APIClient().get(URL).status_code == 401


class TestUsuarioSinDatos:
    def test_ceros_y_nulos_en_cada_ejercicio(self, client):
        assert progress(client) == EMPTY

    def test_las_tandas_sin_intentos_no_cuentan(self, client, user):
        for mode in SETTINGS:
            tanda(user, mode, [])
        assert progress(client) == EMPTY


class TestRunningCount:
    def test_precision_media_en_cada_velocidad(self, client, user):
        tanda(user, "running_count", [OK, OK, OK, KO], speed_ms=1600)  # lenta: 3 de 4
        tanda(user, "running_count", [OK, OK, OK], speed_ms=1200)
        tanda(user, "running_count", [OK, KO, KO], speed_ms=1200)  # media: 4 de 6 en dos tandas
        tanda(user, "running_count", [OK, KO], speed_ms=700)  # rápida: 1 de 2
        data = progress(client)

        assert [s["speed"] for s in data["running_count"]["by_speed"]] == ["slow", "medium", "fast"]
        speeds = by_speed(data)
        assert (speeds["slow"]["attempts"], speeds["slow"]["correct"], speeds["slow"]["accuracy"]) == (4, 3, 75.0)
        assert (speeds["medium"]["attempts"], speeds["medium"]["correct"], speeds["medium"]["accuracy"]) == (6, 4, 66.7)
        assert (speeds["fast"]["attempts"], speeds["fast"]["correct"], speeds["fast"]["accuracy"]) == (2, 1, 50.0)
        # Y el total del ejercicio: 8 de 12.
        rc = data["running_count"]
        assert (rc["attempts"], rc["correct"], rc["accuracy"]) == (12, 8, 66.7)

    @pytest.mark.parametrize(
        "speed_ms, speed",
        [
            (3000, "slow"),
            (1600, "slow"),
            (1400, "slow"),
            (1399, "medium"),
            (1200, "medium"),
            (950, "medium"),
            (949, "fast"),
            (700, "fast"),
            (200, "fast"),
        ],
    )
    def test_tramos_de_velocidad(self, client, user, speed_ms, speed):
        tanda(user, "running_count", [OK], speed_ms=speed_ms)
        data = progress(client)
        assert {s: v["attempts"] for s, v in by_speed(data).items()} == {
            s: int(s == speed) for s in ("slow", "medium", "fast")
        }
        assert data["running_count"]["recent_sessions"][0]["speed"] == speed

    def test_una_velocidad_sin_intentos_queda_vacia(self, client, user):
        tanda(user, "running_count", [OK, KO], speed_ms=1200)
        speeds = by_speed(progress(client))
        assert speeds["slow"] == {"speed": "slow", **no_stats()}
        assert speeds["fast"] == {"speed": "fast", **no_stats()}
        assert speeds["medium"]["accuracy"] == 50.0

    def test_solo_cuenta_los_intentos_de_running_count(self, client, user):
        tanda(user, "true_count", [OK, OK])
        tanda(user, "basic_strategy", [KO])
        tanda(user, "running_count", [KO, OK, OK], speed_ms=1600)
        data = progress(client)
        assert data["running_count"]["attempts"] == 3
        assert by_speed(data)["slow"]["accuracy"] == 66.7


class TestTrueCount:
    def test_tiempo_medio_de_respuesta_de_todos_los_intentos(self, client, user):
        tanda(user, "true_count", [OK, KO], ms=[1000, 2000])
        tanda(user, "true_count", [OK], ms=[6000])
        tc = progress(client)["true_count"]
        assert tc["attempts"] == 3
        # (1000 + 2000 + 6000) / 3, no la media de las medias de cada tanda (3750).
        assert tc["avg_response_ms"] == 3000

    @pytest.mark.parametrize("times, avg", [([1000, 1001], 1001), ([1000, 1000, 1001], 1000), ([999, 1000], 1000)])
    def test_el_tiempo_medio_se_redondea_al_milisegundo_mas_cercano(self, client, user, times, avg):
        tanda(user, "true_count", [OK] * len(times), ms=times)
        assert progress(client)["true_count"]["avg_response_ms"] == avg

    def test_solo_cuenta_los_intentos_de_true_count(self, client, user):
        tanda(user, "running_count", [OK], ms=9000)
        tanda(user, "basic_strategy", [OK], ms=9000)
        tanda(user, "true_count", [OK], ms=2500)
        tc = progress(client)["true_count"]
        assert (tc["attempts"], tc["avg_response_ms"]) == (1, 2500)


class TestEstrategia:
    def test_porcentaje_de_aciertos_de_todas_las_tandas(self, client, user):
        tanda(user, "basic_strategy", [OK, KO, OK])
        tanda(user, "basic_strategy", [OK, OK, KO])
        bs = progress(client)["basic_strategy"]
        assert (bs["attempts"], bs["correct"], bs["accuracy"]) == (6, 4, 66.7)

    @pytest.mark.parametrize(
        "results, accuracy",
        [([OK], 100.0), ([KO], 0.0), ([OK, KO, KO], 33.3), ([OK] + [KO] * 7, 12.5), ([OK] * 5 + [KO], 83.3)],
    )
    def test_el_porcentaje_se_redondea_a_un_decimal(self, client, user, results, accuracy):
        tanda(user, "basic_strategy", results)
        assert progress(client)["basic_strategy"]["accuracy"] == accuracy

    def test_solo_cuenta_los_intentos_de_estrategia(self, client, user):
        tanda(user, "running_count", [KO, KO])
        tanda(user, "true_count", [KO])
        tanda(user, "basic_strategy", [OK])
        bs = progress(client)["basic_strategy"]
        assert (bs["attempts"], bs["accuracy"]) == (1, 100.0)


class TestUltimasTandas:
    def test_las_10_ultimas_de_la_mas_antigua_a_la_mas_reciente(self, client, user):
        sessions = [tanda(user, "basic_strategy", [OK]) for _ in range(12)]
        recent = progress(client)["basic_strategy"]["recent_sessions"]
        assert [s["id"] for s in recent] == [s.id for s in sessions[2:]]

    def test_se_ordenan_por_su_fecha_de_inicio(self, client, user):
        late = tanda(user, "true_count", [OK], at=BASE + dt.timedelta(hours=2))
        early = tanda(user, "true_count", [OK], at=BASE)
        middle = tanda(user, "true_count", [OK], at=BASE + dt.timedelta(hours=1))
        recent = progress(client)["true_count"]["recent_sessions"]
        assert [s["id"] for s in recent] == [early.id, middle.id, late.id]

    def test_cada_tanda_con_sus_aciertos_y_su_tiempo_medio(self, client, user):
        session = tanda(user, "true_count", [OK, KO, OK, OK], ms=[1000, 2000, 3000, 6000])
        (entry,) = progress(client)["true_count"]["recent_sessions"]
        assert parse_datetime(entry.pop("started_at")) == session.started_at
        assert entry == {"id": session.id, "attempts": 4, "correct": 3, "accuracy": 75.0, "avg_response_ms": 3000}

    def test_las_de_running_count_llevan_su_velocidad(self, client, user):
        session = tanda(user, "running_count", [OK, KO], ms=[4000, 5000], speed_ms=700)
        (entry,) = progress(client)["running_count"]["recent_sessions"]
        assert parse_datetime(entry.pop("started_at")) == session.started_at
        assert entry == {
            "id": session.id,
            "attempts": 2,
            "correct": 1,
            "accuracy": 50.0,
            "avg_response_ms": 4500,
            "speed": "fast",
            "speed_ms": 700,
        }

    def test_las_tandas_sin_intentos_no_ocupan_hueco(self, client, user):
        with_attempts = []
        for _ in range(11):
            with_attempts.append(tanda(user, "running_count", [OK]))
            tanda(user, "running_count", [])
        recent = progress(client)["running_count"]["recent_sessions"]
        assert [s["id"] for s in recent] == [s.id for s in with_attempts[1:]]

    def test_cada_ejercicio_tiene_sus_tandas(self, client, user):
        rc = tanda(user, "running_count", [OK])
        tc = tanda(user, "true_count", [OK])
        bs = tanda(user, "basic_strategy", [OK])
        data = progress(client)
        assert [s["id"] for s in data["running_count"]["recent_sessions"]] == [rc.id]
        assert [s["id"] for s in data["true_count"]["recent_sessions"]] == [tc.id]
        assert [s["id"] for s in data["basic_strategy"]["recent_sessions"]] == [bs.id]


class TestOtrosUsuarios:
    def test_no_cuentan_los_datos_de_otros_usuarios(self, client, make_user):
        other = make_user()
        for mode in SETTINGS:
            tanda(other, mode, [OK, KO])
        assert progress(client) == EMPTY

    def test_cada_usuario_ve_solo_lo_suyo(self, client, user, make_user):
        tanda(make_user(), "basic_strategy", [KO, KO, KO])
        tanda(user, "basic_strategy", [OK])
        bs = progress(client)["basic_strategy"]
        assert (bs["attempts"], bs["accuracy"], len(bs["recent_sessions"])) == (1, 100.0, 1)
