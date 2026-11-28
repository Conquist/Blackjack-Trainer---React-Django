"""Progresar: borrar todas tus estadísticas.

`POST /api/progress/reset/` borra lo que alimenta Progresar: las tandas de Entrenar (con sus intentos),
el historial de la mesa (rondas, manos y decisiones, y las partidas ya terminadas) y los movimientos de
saldo. Se quedan la cuenta, el saldo actual y la partida abierta con sus reglas. Con una ronda en juego
no se borra nada (409). Solo toca los datos del usuario.
"""

from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.game.models import Decision, GameSession, Hand, Round
from apps.game.tests.test_play_api import CURRENT, SESSIONS, actions_url, stack, start
from apps.training.models import TrainingAttempt, TrainingSession
from apps.users.models import BalanceTransaction

URL = "/api/progress/reset/"


@pytest.fixture
def client(user):
    c = APIClient()
    c.force_login(user)
    return c


def play_hand(client, bet=25):
    """Una mano que se pierde (17 contra 19) y deja una decisión guardada."""
    sid = client.get(CURRENT).json()["id"]
    stack(sid, ("10S", "7H"), ("9D", "KC"))
    rid = start(client, sid, bet).json()["id"]
    client.post(actions_url(rid), {"action": "stand"}, format="json")


def train(client):
    sid = client.post("/api/training/sessions/", {"mode": "true_count"}, format="json").json()["id"]
    r = client.post(
        f"/api/training/sessions/{sid}/attempts/",
        {"prompt": {"running_count": 6, "decks_remaining": 3}, "answer": "2", "response_ms": 1000},
        format="json",
    )
    assert r.status_code == 201


def fill(client):
    """Partida terminada con una mano, recarga, partida nueva (tardía) con otra mano y una tanda."""
    play_hand(client)
    assert client.post("/api/users/reload/").status_code == 200
    assert client.post(SESSIONS, {"surrender": "late"}, format="json").status_code == 201
    play_hand(client)
    train(client)


def test_sin_sesion_401(db):
    assert APIClient().post(URL).status_code == 401


def test_solo_post(client):
    assert client.get(URL).status_code == 405


def test_borra_las_estadisticas_y_conserva_saldo_y_reglas(client, user):
    fill(client)
    user.refresh_from_db()
    balance = user.virtual_balance
    assert balance == Decimal("975.00")
    open_session = GameSession.objects.get(user=user, ended_at__isnull=True)

    r = client.post(URL)
    assert r.status_code == 204

    assert not TrainingSession.objects.filter(user=user).exists()
    assert not TrainingAttempt.objects.filter(session__user=user).exists()
    assert not Round.objects.filter(session__user=user).exists()
    assert not Hand.objects.filter(round__session__user=user).exists()
    assert not Decision.objects.filter(hand__round__session__user=user).exists()
    assert not BalanceTransaction.objects.filter(user=user).exists()
    # La partida abierta sigue, con sus reglas; las terminadas se van.
    assert list(GameSession.objects.filter(user=user)) == [open_session]
    assert client.get(CURRENT).json()["rules"]["surrender"] == "late"
    user.refresh_from_db()
    assert user.virtual_balance == balance


def test_progresar_queda_vacio(client, user):
    fill(client)
    client.post(URL)

    training = client.get("/api/progress/training/").json()
    assert all(training[mode]["attempts"] == 0 for mode in ("running_count", "true_count", "basic_strategy"))
    assert client.get("/api/progress/balance/").json() == {
        "since": None,
        "start_balance": "975.00",
        "hands": 0,
        "net": "0.00",
        "points": [],
    }


def test_despues_se_vuelve_a_contar_desde_el_saldo_actual(client):
    fill(client)
    client.post(URL)
    play_hand(client)
    data = client.get("/api/progress/balance/").json()
    assert (data["start_balance"], data["hands"], data["net"]) == ("975.00", 1, "-25.00")
    assert data["points"][0]["balance"] == "950.00"


def test_con_una_ronda_en_juego_no_borra_nada(client, user):
    fill(client)
    sid = client.get(CURRENT).json()["id"]
    stack(sid, ("10S", "7H"), ("9D", "7C"))
    start(client, sid)

    r = client.post(URL)
    assert r.status_code == 409
    assert "ronda" in r.json()["detail"]
    assert TrainingSession.objects.filter(user=user).exists()
    assert Round.objects.filter(session__user=user).count() == 3
    assert BalanceTransaction.objects.filter(user=user).exists()


def test_no_toca_los_datos_de_otro_usuario(client, make_user):
    other_user = make_user()
    other = APIClient()
    other.force_login(other_user)
    fill(other)
    counts = (
        TrainingSession.objects.filter(user=other_user).count(),
        Round.objects.filter(session__user=other_user).count(),
        BalanceTransaction.objects.filter(user=other_user).count(),
    )
    fill(client)

    assert client.post(URL).status_code == 204
    assert (
        TrainingSession.objects.filter(user=other_user).count(),
        Round.objects.filter(session__user=other_user).count(),
        BalanceTransaction.objects.filter(user=other_user).count(),
    ) == counts
    assert other.get("/api/progress/balance/").json()["hands"] == 1
