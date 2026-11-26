"""Recarga del saldo virtual hasta 1.000 fichas."""

from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.users.models import BalanceTransaction

URL = "/api/users/reload/"


@pytest.fixture
def client(user):
    c = APIClient()
    c.force_login(user)
    return c


def test_recarga_hasta_1000_y_anota_el_movimiento(client, user):
    user.virtual_balance = Decimal("120.50")
    user.save()
    r = client.post(URL)
    assert r.status_code == 200
    assert r.json()["virtual_balance"] == "1000.00"
    user.refresh_from_db()
    assert user.virtual_balance == Decimal("1000")
    tx = BalanceTransaction.objects.get(user=user, kind="reload")
    assert (tx.amount, tx.balance_after) == (Decimal("879.50"), Decimal("1000"))


def test_recarga_desde_cero(client, user):
    user.virtual_balance = Decimal("0")
    user.save()
    assert client.post(URL).json()["virtual_balance"] == "1000.00"


@pytest.mark.parametrize("amount", ["1000", "1500.25"])
def test_con_1000_o_mas_no_se_recarga(client, user, amount):
    user.virtual_balance = Decimal(amount)
    user.save()
    r = client.post(URL)
    assert r.status_code == 400
    user.refresh_from_db()
    assert user.virtual_balance == Decimal(amount)
    assert not BalanceTransaction.objects.filter(user=user, kind="reload").exists()
