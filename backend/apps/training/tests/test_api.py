"""API de entrenamiento: sesiones e intentos.

El navegador genera cada ejercicio y mide el tiempo de respuesta. El servidor comprueba el
enunciado, calcula la respuesta correcta y guarda el intento con su acierto y su tiempo: nunca se
fía de un acierto que diga el cliente.
"""

import pytest
from rest_framework.test import APIClient

from apps.training.models import TrainingAttempt, TrainingSession

SESSIONS = "/api/training/sessions/"
RC_CARDS = ["KS", "4H", "7D", "2C", "AS", "5H"]  # Running Count +1 (la secuencia de la academia)
STRATEGY_DEFAULTS = {"decks": 6, "dealer_hits_soft_17": False, "double_after_split": True, "surrender": "early"}


def attempts_url(session_id):
    return f"/api/training/sessions/{session_id}/attempts/"


@pytest.fixture
def client(user):
    c = APIClient()
    c.force_login(user)
    return c


@pytest.fixture
def other_client(make_user):
    c = APIClient()
    c.force_login(make_user())
    return c


def start(client, mode, **settings):
    r = client.post(SESSIONS, {"mode": mode, "settings": settings}, format="json")
    assert r.status_code == 201, r.json()
    return r.json()


def answer(client, session_id, prompt, text, response_ms=1500):
    return client.post(
        attempts_url(session_id), {"prompt": prompt, "answer": text, "response_ms": response_ms}, format="json"
    )


class TestSinSesion:
    @pytest.mark.parametrize("url", [SESSIONS, attempts_url(1)])
    def test_401(self, db, url):
        assert APIClient().post(url, {}, format="json").status_code == 401


class TestSesiones:
    def test_running_count_con_ajustes_por_defecto(self, client, user):
        data = start(client, "running_count")
        assert data["mode"] == "running_count"
        assert data["settings"] == {"cards": 12, "speed_ms": 1200}
        assert data["started_at"]
        assert data["finished_at"] is None
        session = TrainingSession.objects.get(pk=data["id"])
        assert session.user == user
        assert session.mode == "running_count"
        assert session.settings == {"cards": 12, "speed_ms": 1200}

    def test_true_count_con_ajustes_por_defecto(self, client):
        assert start(client, "true_count")["settings"] == {"decks": 6}

    def test_estrategia_con_las_reglas_de_la_mesa_por_defecto(self, client):
        assert start(client, "basic_strategy")["settings"] == STRATEGY_DEFAULTS

    def test_ajustes_propios(self, client):
        assert start(client, "running_count", cards=20, speed_ms=400)["settings"] == {"cards": 20, "speed_ms": 400}
        assert start(client, "true_count", decks=8)["settings"] == {"decks": 8}
        custom = {"decks": 1, "dealer_hits_soft_17": True, "double_after_split": False, "surrender": "none"}
        assert start(client, "basic_strategy", **custom)["settings"] == custom

    def test_los_ajustes_de_otro_modo_no_se_guardan(self, client):
        data = start(client, "true_count", decks=8, speed_ms=400)
        assert data["settings"] == {"decks": 8}
        assert TrainingSession.objects.get(pk=data["id"]).settings == {"decks": 8}

    def test_sin_ajustes_tambien_vale(self, client):
        r = client.post(SESSIONS, {"mode": "true_count"}, format="json")
        assert r.status_code == 201
        assert r.json()["settings"] == {"decks": 6}

    @pytest.mark.parametrize("mode", ["velocidad", "", None])
    def test_modo_no_valido(self, client, mode):
        r = client.post(SESSIONS, {"mode": mode}, format="json")
        assert r.status_code == 400
        assert "mode" in r.json()
        assert TrainingSession.objects.count() == 0

    @pytest.mark.parametrize(
        "mode, values, field",
        [
            ("running_count", {"cards": 0}, "cards"),
            ("running_count", {"cards": 53}, "cards"),
            ("running_count", {"cards": "muchas"}, "cards"),
            ("running_count", {"speed_ms": 100}, "speed_ms"),
            ("running_count", {"speed_ms": 5000}, "speed_ms"),
            ("true_count", {"decks": 0}, "decks"),
            ("true_count", {"decks": 9}, "decks"),
            ("basic_strategy", {"decks": 9}, "decks"),
            ("basic_strategy", {"dealer_hits_soft_17": "a veces"}, "dealer_hits_soft_17"),
            ("basic_strategy", {"surrender": "a veces"}, "surrender"),
        ],
    )
    def test_ajustes_no_validos(self, client, mode, values, field):
        # «values» y no «settings»: ese nombre es el fixture de pytest-django que usa conftest.py.
        r = client.post(SESSIONS, {"mode": mode, "settings": values}, format="json")
        assert r.status_code == 400
        assert field in r.json()["settings"]
        assert TrainingSession.objects.count() == 0

    def test_los_ajustes_tienen_que_ser_un_objeto(self, client):
        r = client.post(SESSIONS, {"mode": "true_count", "settings": [6]}, format="json")
        assert r.status_code == 400
        assert "settings" in r.json()

    def test_una_sesion_nueva_cierra_la_anterior(self, client):
        first = start(client, "running_count")
        second = start(client, "true_count")
        assert TrainingSession.objects.get(pk=first["id"]).finished_at is not None
        assert TrainingSession.objects.get(pk=second["id"]).finished_at is None

    def test_no_cierra_las_de_otro_usuario(self, client, other_client):
        theirs = start(other_client, "running_count")
        start(client, "running_count")
        assert TrainingSession.objects.get(pk=theirs["id"]).finished_at is None


class TestRunningCount:
    @pytest.fixture
    def sid(self, client):
        return start(client, "running_count", cards=6)["id"]

    def test_acierto(self, client, sid):
        r = answer(client, sid, {"cards": RC_CARDS}, "+1", response_ms=2300)
        assert r.status_code == 201
        data = r.json()
        assert data["order"] == 1
        assert data["prompt"] == {"cards": RC_CARDS}
        assert (data["expected_answer"], data["user_answer"], data["is_correct"]) == ("1", "1", True)
        assert data["response_ms"] == 2300

        a = TrainingAttempt.objects.get()
        assert a.session_id == sid
        assert (a.order, a.prompt, a.response_ms) == (1, {"cards": RC_CARDS}, 2300)
        assert (a.expected_answer, a.user_answer, a.is_correct) == ("1", "1", True)

    def test_fallo(self, client, sid):
        data = answer(client, sid, {"cards": RC_CARDS}, "2").json()
        assert (data["expected_answer"], data["user_answer"], data["is_correct"]) == ("1", "2", False)
        assert TrainingAttempt.objects.get().is_correct is False

    def test_conteo_negativo_con_el_signo_menos_tipografico(self, client, sid):
        cards = ["KS", "QH", "AS", "10D", "9C", "JH"]  # −5
        data = answer(client, sid, {"cards": cards}, "−5").json()
        assert (data["expected_answer"], data["user_answer"], data["is_correct"]) == ("-5", "-5", True)

    def test_los_intentos_se_numeran_en_orden(self, client, sid):
        orders = [answer(client, sid, {"cards": RC_CARDS}, "1").json()["order"] for _ in range(3)]
        assert orders == [1, 2, 3]
        assert list(TrainingAttempt.objects.values_list("order", flat=True)) == [1, 2, 3]

    def test_cada_sesion_empieza_en_uno(self, client, sid):
        answer(client, sid, {"cards": RC_CARDS}, "1")
        other = start(client, "running_count", cards=6)["id"]
        assert answer(client, other, {"cards": RC_CARDS}, "1").json()["order"] == 1

    @pytest.mark.parametrize(
        "prompt",
        [
            {"cards": RC_CARDS[:5]},  # no son las 6 cartas de los ajustes
            {"cards": RC_CARDS + ["2S"]},
            {"cards": ["KS", "4H", "7D", "2C", "AS", "1H"]},  # carta no válida
            {"cards": ["KS", "4H", "7D", "2C", "AS", "5X"]},
            {"cards": "KS 4H 7D 2C AS 5H"},
            {},
            "KS 4H",
        ],
    )
    def test_enunciado_no_valido(self, client, sid, prompt):
        r = answer(client, sid, prompt, "1")
        assert r.status_code == 400
        assert "prompt" in r.json()
        assert TrainingAttempt.objects.count() == 0

    @pytest.mark.parametrize("text", ["uno", "1,5", "1.5", "+-1"])
    def test_respuesta_que_no_es_un_numero_entero(self, client, sid, text):
        r = answer(client, sid, {"cards": RC_CARDS}, text)
        assert r.status_code == 400
        assert r.json()["answer"] == ["Escribe un número entero."]
        assert TrainingAttempt.objects.count() == 0

    def test_respuesta_vacia(self, client, sid):
        r = answer(client, sid, {"cards": RC_CARDS}, "")
        assert r.status_code == 400
        assert "answer" in r.json()
        assert TrainingAttempt.objects.count() == 0


class TestTrueCount:
    @pytest.fixture
    def sid(self, client):
        return start(client, "true_count")["id"]  # zapato de 6 barajas

    def test_acierto(self, client, sid):
        # 7 ÷ 2,5 = 2,8 → +3
        r = answer(client, sid, {"running_count": 7, "decks_remaining": 2.5}, "+3")
        assert r.status_code == 201
        data = r.json()
        assert data["prompt"] == {"running_count": 7, "decks_remaining": 2.5}
        assert (data["expected_answer"], data["user_answer"], data["is_correct"]) == ("3", "3", True)
        assert TrainingAttempt.objects.get().is_correct is True

    def test_los_medios_se_alejan_del_cero(self, client, sid):
        # −5 ÷ 2 = −2,5 → −3
        data = answer(client, sid, {"running_count": -5, "decks_remaining": 2}, "-2").json()
        assert (data["expected_answer"], data["user_answer"], data["is_correct"]) == ("-3", "-2", False)

    def test_con_todo_el_zapato_por_jugar(self, client, sid):
        data = answer(client, sid, {"running_count": 6, "decks_remaining": 6}, "1").json()
        assert (data["expected_answer"], data["is_correct"]) == ("1", True)

    @pytest.mark.parametrize(
        "prompt",
        [
            {"running_count": 6, "decks_remaining": 0},
            {"running_count": 6, "decks_remaining": -1},
            {"running_count": 6, "decks_remaining": 2.3},  # en medias barajas
            {"running_count": 6, "decks_remaining": 6.5},  # más de las que tiene el zapato
            {"running_count": 2.5, "decks_remaining": 2},  # el Running Count es entero
            {"running_count": 100, "decks_remaining": 2},
            {"running_count": 6},
            {"decks_remaining": 2},
        ],
    )
    def test_enunciado_no_valido(self, client, sid, prompt):
        r = answer(client, sid, prompt, "1")
        assert r.status_code == 400
        assert "prompt" in r.json()
        assert TrainingAttempt.objects.count() == 0


class TestEstrategia:
    def test_16_contra_10_se_rinde(self, client):
        sid = start(client, "basic_strategy")["id"]
        r = answer(client, sid, {"cards": ["10C", "6D"], "dealer_upcard": "KS"}, "stand")
        assert r.status_code == 201
        data = r.json()
        assert (data["expected_answer"], data["user_answer"], data["is_correct"]) == ("surrender", "stand", False)
        a = TrainingAttempt.objects.get()
        assert (a.expected_answer, a.user_answer, a.is_correct) == ("surrender", "stand", False)

    def test_sin_rendicion_16_contra_10_se_pide(self, client):
        sid = start(client, "basic_strategy", surrender="none")["id"]
        data = answer(client, sid, {"cards": ["10C", "6D"], "dealer_upcard": "KS"}, "hit").json()
        assert (data["expected_answer"], data["is_correct"]) == ("hit", True)

    def test_se_corrige_con_las_reglas_de_la_sesion(self, client):
        prompt = {"cards": ["5C", "6D"], "dealer_upcard": "AS"}  # 11 contra As
        s17 = start(client, "basic_strategy")["id"]
        assert answer(client, s17, prompt, "double").json()["expected_answer"] == "hit"
        h17 = start(client, "basic_strategy", dealer_hits_soft_17=True)["id"]
        assert answer(client, h17, prompt, "double").json()["expected_answer"] == "double"

    def test_el_enunciado_guarda_la_situacion_de_la_mano(self, client):
        sid = start(client, "basic_strategy")["id"]
        soft = answer(client, sid, {"cards": ["AC", "7D"], "dealer_upcard": "9S"}, "hit").json()
        assert soft["prompt"] == {
            "cards": ["AC", "7D"],
            "dealer_upcard": "9S",
            "player_total": 18,
            "soft": True,
            "pair": False,
            "dealer_value": 9,
        }
        pair = answer(client, sid, {"cards": ["8C", "8D"], "dealer_upcard": "AS"}, "split").json()
        assert (pair["prompt"]["player_total"], pair["prompt"]["soft"], pair["prompt"]["pair"]) == (16, False, True)
        assert pair["prompt"]["dealer_value"] == 11
        assert TrainingAttempt.objects.get(order=1).prompt == soft["prompt"]

    @pytest.mark.parametrize("action", ["split", "insurance", "rendirse", ""])
    def test_jugada_no_permitida(self, client, action):
        sid = start(client, "basic_strategy")["id"]
        r = answer(client, sid, {"cards": ["10C", "6D"], "dealer_upcard": "KS"}, action)
        assert r.status_code == 400
        assert "answer" in r.json()
        assert TrainingAttempt.objects.count() == 0

    def test_con_pareja_se_puede_dividir(self, client):
        sid = start(client, "basic_strategy")["id"]
        data = answer(client, sid, {"cards": ["10C", "KD"], "dealer_upcard": "6S"}, "split").json()
        assert (data["expected_answer"], data["is_correct"]) == ("stand", False)

    def test_sin_rendicion_no_se_puede_rendir(self, client):
        sid = start(client, "basic_strategy", surrender="none")["id"]
        r = answer(client, sid, {"cards": ["10C", "6D"], "dealer_upcard": "KS"}, "surrender")
        assert r.status_code == 400
        assert "answer" in r.json()

    @pytest.mark.parametrize(
        "prompt",
        [
            {"cards": ["AC", "KD"], "dealer_upcard": "9S"},  # blackjack: no hay nada que decidir
            {"cards": ["10C", "2D", "4H"], "dealer_upcard": "9S"},  # solo la primera decisión
            {"cards": ["10C"], "dealer_upcard": "9S"},
            {"cards": ["10C", "6X"], "dealer_upcard": "9S"},
            {"cards": ["10C", "6D"], "dealer_upcard": "1S"},
            {"cards": ["10C", "6D"]},
            {"dealer_upcard": "9S"},
        ],
    )
    def test_enunciado_no_valido(self, client, prompt):
        sid = start(client, "basic_strategy")["id"]
        r = answer(client, sid, prompt, "hit")
        assert r.status_code == 400
        assert "prompt" in r.json()
        assert TrainingAttempt.objects.count() == 0


class TestTiempo:
    @pytest.fixture
    def sid(self, client):
        return start(client, "running_count", cards=6)["id"]

    @pytest.mark.parametrize("ms", [0, 600_000])
    def test_limites_validos(self, client, sid, ms):
        r = answer(client, sid, {"cards": RC_CARDS}, "1", response_ms=ms)
        assert r.status_code == 201
        assert TrainingAttempt.objects.get().response_ms == ms

    @pytest.mark.parametrize("ms", [-1, 600_001, "rápido", None, 1.5])
    def test_no_valido(self, client, sid, ms):
        r = answer(client, sid, {"cards": RC_CARDS}, "1", response_ms=ms)
        assert r.status_code == 400
        assert "response_ms" in r.json()
        assert TrainingAttempt.objects.count() == 0

    def test_es_obligatorio(self, client, sid):
        r = client.post(attempts_url(sid), {"prompt": {"cards": RC_CARDS}, "answer": "1"}, format="json")
        assert r.status_code == 400
        assert "response_ms" in r.json()


class TestAcceso:
    def test_sesion_de_otro_usuario(self, client, other_client):
        theirs = start(other_client, "running_count", cards=6)["id"]
        assert answer(client, theirs, {"cards": RC_CARDS}, "1").status_code == 404
        assert TrainingAttempt.objects.count() == 0

    def test_sesion_que_no_existe(self, client):
        assert answer(client, 9999, {"cards": RC_CARDS}, "1").status_code == 404

    def test_sesion_terminada(self, client):
        old = start(client, "running_count", cards=6)["id"]
        start(client, "true_count")
        r = answer(client, old, {"cards": RC_CARDS}, "1")
        assert r.status_code == 409
        assert r.json()["detail"] == "Esta sesión ya ha terminado: empieza otra."
        assert TrainingAttempt.objects.count() == 0
