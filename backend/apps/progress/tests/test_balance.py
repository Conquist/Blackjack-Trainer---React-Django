"""Progresar: ganancias y pérdidas de la mesa desde la última recarga de saldo.

Cada recarga queda como `BalanceTransaction` de tipo `reload` y cada mano (ronda) liquidada guarda su
resultado neto. La serie es el acumulado de las manos que empezaron después de la última recarga
(una ronda que ya estaba en juego al recargar no cuenta), con el saldo que quedó tras cada una.
Sin recargas, cuenta desde el principio.
"""

from decimal import Decimal

import pytest
from django.utils.dateparse import parse_datetime
from rest_framework.test import APIClient

from apps.game.tests.test_play_api import CURRENT, actions_url, stack, start
from apps.users.models import BalanceTransaction

URL = "/api/progress/balance/"
RELOAD = "/api/users/reload/"

# Manos con resultado conocido (apuesta 25 salvo que se diga otra cosa).
WIN = (("10S", "9H"), ("10D", "7C"), "stand")  # 19 contra 17: +25
LOSE = (("10S", "7H"), ("9D", "KC"), "stand")  # 17 contra 19: −25
PUSH = (("10S", "8H"), ("10D", "8C"), "stand")  # 18 contra 18: 0
SURRENDER = (("10S", "6H"), ("9D", "7C"), "surrender")  # −la mitad


@pytest.fixture
def client(user):
    c = APIClient()
    c.force_login(user)
    return c


def play(client, hand, bet=25):
    player, dealer, action = hand
    sid = client.get(CURRENT).json()["id"]
    stack(sid, player, dealer)
    rid = start(client, sid, bet).json()["id"]
    r = client.post(actions_url(rid), {"action": action}, format="json")
    assert r.json()["status"] == "settled"
    return rid


def reload(client):
    assert client.post(RELOAD).status_code == 200


def series(client):
    r = client.get(URL)
    assert r.status_code == 200
    return r.json()


def test_sin_sesion_401(db):
    assert APIClient().get(URL).status_code == 401


def test_sin_manos(client):
    assert series(client) == {"since": None, "start_balance": "1000.00", "hands": 0, "net": "0.00", "points": []}


def test_sin_recarga_cuenta_desde_el_principio(client):
    first = play(client, WIN)
    second = play(client, LOSE, bet=50)
    data = series(client)
    assert data["since"] is None
    assert data["start_balance"] == "1000.00"
    assert (data["hands"], data["net"]) == (2, "-25.00")
    assert [(p["round"], p["net"], p["cumulative"], p["balance"]) for p in data["points"]] == [
        (first, "25.00", "25.00", "1025.00"),
        (second, "-50.00", "-25.00", "975.00"),
    ]
    assert all(parse_datetime(p["settled_at"]) for p in data["points"])


def test_solo_las_manos_posteriores_a_la_ultima_recarga(client, user):
    play(client, LOSE)  # 975
    reload(client)  # 1000
    play(client, LOSE)  # 975
    play(client, LOSE)  # 950
    reload(client)  # 1000: la última
    after = [play(client, WIN), play(client, LOSE, bet=50), play(client, PUSH), play(client, SURRENDER, bet=20)]

    data = series(client)
    last_reload = BalanceTransaction.objects.filter(user=user, kind="reload").last()
    assert parse_datetime(data["since"]) == last_reload.created_at
    assert data["start_balance"] == "1000.00"
    assert data["hands"] == 4
    assert data["net"] == "-35.00"
    assert [p["round"] for p in data["points"]] == after
    assert [p["net"] for p in data["points"]] == ["25.00", "-50.00", "0.00", "-10.00"]
    assert [p["cumulative"] for p in data["points"]] == ["25.00", "-25.00", "-25.00", "-35.00"]
    assert [p["balance"] for p in data["points"]] == ["1025.00", "975.00", "975.00", "965.00"]


def test_justo_tras_recargar_no_hay_manos(client):
    play(client, LOSE)
    reload(client)
    data = series(client)
    assert data["since"] is not None
    assert (data["hands"], data["net"], data["points"]) == (0, "0.00", [])


def test_la_ronda_en_juego_no_cuenta(client):
    play(client, WIN)
    sid = client.get(CURRENT).json()["id"]
    stack(sid, ("10S", "7H"), ("9D", "7C"))
    start(client, sid)  # sin terminar
    assert series(client)["hands"] == 1


def test_la_ronda_empezada_antes_de_recargar_no_cuenta(client):
    sid = client.get(CURRENT).json()["id"]
    stack(sid, ("10S", "9H"), ("10D", "7C"))
    rid = start(client, sid).json()["id"]  # apuesta 25: quedan 975
    reload(client)  # sube a 1000 con la ronda en juego
    client.post(actions_url(rid), {"action": "stand"}, format="json")  # gana después de recargar
    later = play(client, LOSE)
    data = series(client)
    assert [p["round"] for p in data["points"]] == [later]
    assert data["net"] == "-25.00"


def test_doblar_y_dividir_cuentan_su_resultado_neto(client):
    sid = client.get(CURRENT).json()["id"]
    stack(sid, ("6C", "5H"), ("10D", "7C"), then=["10H"])  # 21 doblando contra 17: +50
    rid = start(client, sid).json()["id"]
    client.post(actions_url(rid), {"action": "double"}, format="json")
    data = series(client)
    assert [(p["net"], p["balance"]) for p in data["points"]] == [("50.00", "1050.00")]


def test_no_ve_los_datos_de_otro_usuario(client, make_user):
    other = APIClient()
    other.force_login(make_user())
    play(other, LOSE)
    reload(other)
    play(other, WIN)
    play(client, PUSH)

    mine = series(client)
    assert mine["since"] is None
    assert [p["net"] for p in mine["points"]] == ["0.00"]
    theirs = series(other)
    assert [p["net"] for p in theirs["points"]] == ["25.00"]
