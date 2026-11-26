import itertools

import pytest
from django.contrib.auth import get_user_model

_seq = itertools.count(1)


@pytest.fixture
def make_user(db):
    """Crea usuarios con nombre y email únicos. Acepta campos extra como kwargs."""

    def _make_user(**kwargs):
        n = next(_seq)
        kwargs.setdefault("username", f"jugador{n}")
        kwargs.setdefault("email", f"jugador{n}@example.com")
        kwargs.setdefault("password", "una-clave-larga-123")
        return get_user_model().objects.create_user(**kwargs)

    return _make_user


@pytest.fixture
def user(make_user):
    return make_user()
