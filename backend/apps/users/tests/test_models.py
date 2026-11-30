from decimal import Decimal

import pytest
from django.db import DataError, IntegrityError, transaction

from apps.users.models import BalanceTransaction, User

pytestmark = pytest.mark.django_db


def assert_integrity_error(fn):
    # Un CHECK incumplido da IntegrityError; PostgreSQL rechaza antes un texto demasiado largo
    # con DataError (SQLite no limita la longitud). En los dos casos la BD no guarda el dato.
    with pytest.raises((IntegrityError, DataError)), transaction.atomic():
        fn()


class TestUser:
    def test_saldo_inicial_es_1000_fichas(self, user):
        user.refresh_from_db()
        assert user.virtual_balance == Decimal("1000.00")

    def test_nivel_de_experiencia_por_defecto_es_sabe_jugar(self, user):
        user.refresh_from_db()
        assert user.experience_level == User.ExperienceLevel.BASIC == "basic"

    def test_niveles_de_experiencia_disponibles(self):
        assert set(User.ExperienceLevel.values) == {"none", "basic", "counter"}

    def test_saldo_negativo_no_se_puede_guardar(self, user):
        user.virtual_balance = Decimal("-0.01")
        assert_integrity_error(user.save)

    def test_saldo_cero_esta_permitido(self, user):
        user.virtual_balance = Decimal("0.00")
        user.save()
        user.refresh_from_db()
        assert user.virtual_balance == Decimal("0.00")

    def test_nivel_de_experiencia_invalido_no_se_puede_guardar(self, user):
        user.experience_level = "experto"
        assert_integrity_error(user.save)

    def test_email_duplicado_no_se_puede_guardar(self, make_user):
        make_user(email="ana@example.com")
        assert_integrity_error(lambda: make_user(email="ana@example.com"))

    def test_email_duplicado_con_otras_mayusculas_no_se_puede_guardar(self, make_user):
        make_user(email="ana@example.com")
        assert_integrity_error(lambda: make_user(email="ANA@Example.com"))

    def test_la_unicidad_del_email_no_lleva_condicion(self):
        # Decisión de cuando la BD era MySQL (sin índices parciales): se mantiene sin condición,
        # así que solo puede haber un usuario con el email vacío.
        constraint = next(c for c in User._meta.constraints if c.name == "users_user_email_ci_unique")
        assert constraint.condition is None


class TestBalanceTransaction:
    def test_movimiento_valido_se_guarda_con_fecha(self, user):
        tx = BalanceTransaction.objects.create(
            user=user,
            kind=BalanceTransaction.Kind.BET,
            amount=Decimal("-25.00"),
            balance_after=Decimal("975.00"),
        )
        tx.refresh_from_db()
        assert tx.created_at is not None
        assert tx.round is None
        assert list(user.balance_transactions.all()) == [tx]

    def test_tipos_de_movimiento_disponibles(self):
        assert set(BalanceTransaction.Kind.values) == {"initial", "bet", "payout", "reload"}

    def test_importe_cero_no_se_puede_guardar(self, user):
        assert_integrity_error(
            lambda: BalanceTransaction.objects.create(
                user=user, kind="bet", amount=Decimal("0"), balance_after=Decimal("1000")
            )
        )

    def test_saldo_resultante_negativo_no_se_puede_guardar(self, user):
        assert_integrity_error(
            lambda: BalanceTransaction.objects.create(
                user=user, kind="bet", amount=Decimal("-10"), balance_after=Decimal("-10")
            )
        )

    def test_tipo_invalido_no_se_puede_guardar(self, user):
        assert_integrity_error(
            lambda: BalanceTransaction.objects.create(
                user=user, kind="regalo", amount=Decimal("10"), balance_after=Decimal("1010")
            )
        )

    def test_borrar_usuario_borra_sus_movimientos(self, user):
        BalanceTransaction.objects.create(
            user=user, kind="reload", amount=Decimal("100"), balance_after=Decimal("1000")
        )
        user.delete()
        assert BalanceTransaction.objects.count() == 0
