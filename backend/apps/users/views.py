import logging
from decimal import Decimal

from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .authentication import SessionAuthentication401
from .emails import send_activation_email, send_password_reset_email
from .models import BalanceTransaction
from .serializers import (
    ActivateSerializer,
    EmailSerializer,
    LoginSerializer,
    PasswordResetSerializer,
    RegisterSerializer,
    UserSerializer,
)
from .tokens import ActivationError, check_activation_token

logger = logging.getLogger(__name__)


class CsrfProtectedAnonymousView(APIView):
    """DRF solo comprueba el CSRF de usuarios ya autenticados. Login y registro también
    escriben la sesión, así que lo exigimos siempre."""

    def initial(self, request, *args, **kwargs):
        SessionAuthentication401().enforce_csrf(request)
        super().initial(request, *args, **kwargs)


@ensure_csrf_cookie
@api_view(["GET"])
def csrf(request):
    """Entrega la cookie `csrftoken` que el frontend reenvía en la cabecera X-CSRFToken."""
    return Response({"detail": "ok"})


class RegisterView(CsrfProtectedAnonymousView):
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        # Sin sesión: primero hay que activar la cuenta con el enlace del email.
        send_activation_email_safely(user)
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


def send_safely(send, user):
    """Si el servidor de correo falla, la respuesta no cambia (se puede pedir otro enlace)
    y el error queda en el log."""
    try:
        send(user)
    except Exception:
        logger.exception("No se ha podido enviar el email (%s) al usuario %s", send.__name__, user.pk)


def send_activation_email_safely(user):
    send_safely(send_activation_email, user)


ACTIVATION_ERRORS = {
    "invalid": "El enlace de activación no es válido.",
    "expired": "El enlace de activación ha caducado. Pide uno nuevo.",
    "used": "Esta cuenta ya está activada. Inicia sesión.",
}
RESEND_DETAIL = "Si hay una cuenta pendiente de activar con ese email, te hemos enviado un enlace nuevo."


class ActivateView(CsrfProtectedAnonymousView):
    def post(self, request):
        serializer = ActivateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user = check_activation_token(serializer.validated_data["token"])
        except ActivationError as e:
            return Response({"detail": ACTIVATION_ERRORS[e.code], "code": e.code}, status=status.HTTP_400_BAD_REQUEST)
        user.is_active = True
        user.save(update_fields=["is_active"])
        return Response({"detail": "Cuenta activada. Ya puedes iniciar sesión."})


class ResendActivationView(CsrfProtectedAnonymousView):
    """Responde lo mismo exista o no el email, para no revelar qué cuentas hay."""

    def post(self, request):
        serializer = EmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = (
            get_user_model()
            .objects.filter(email__iexact=serializer.validated_data["email"], is_active=False)
            .first()
        )
        if user is not None:
            send_activation_email_safely(user)
        return Response({"detail": RESEND_DETAIL})


FORGOT_DETAIL = "Si el email corresponde a una cuenta, te hemos enviado un enlace para restablecer la contraseña."
RESET_INVALID = {"detail": "El enlace no es válido o ha caducado. Pide uno nuevo.", "code": "invalid_token"}


class ForgotPasswordView(CsrfProtectedAnonymousView):
    """Responde lo mismo exista o no el email. Solo se envía a cuentas activas."""

    def post(self, request):
        serializer = EmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = (
            get_user_model()
            .objects.filter(email__iexact=serializer.validated_data["email"], is_active=True)
            .first()
        )
        if user is not None:
            send_safely(send_password_reset_email, user)
        return Response({"detail": FORGOT_DETAIL})


def user_from_uid(uid):
    try:
        pk = force_str(urlsafe_base64_decode(uid))
        return get_user_model().objects.filter(pk=int(pk)).first()
    except (ValueError, TypeError, OverflowError):
        return None


class PasswordResetView(CsrfProtectedAnonymousView):
    """Fija la contraseña con el enlace del email. El token de Django depende del hash de la
    contraseña y del último login, así que deja de valer en cuanto se usa; caduca a la hora
    (PASSWORD_RESET_TIMEOUT). Cambiar la contraseña cierra las sesiones abiertas."""

    def post(self, request):
        serializer = PasswordResetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = user_from_uid(data["uid"])
        if user is None or not user.is_active or not default_token_generator.check_token(user, data["token"]):
            return Response(RESET_INVALID, status=status.HTTP_400_BAD_REQUEST)
        try:
            validate_password(data["password"], user=user)
        except DjangoValidationError as e:
            return Response({"password": list(e.messages)}, status=status.HTTP_400_BAD_REQUEST)
        user.set_password(data["password"])
        user.save(update_fields=["password"])
        return Response({"detail": "Contraseña cambiada. Ya puedes iniciar sesión con la nueva."})


class LoginView(CsrfProtectedAnonymousView):
    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        try:
            serializer.is_valid(raise_exception=True)
        except ValidationError as e:
            if "inactive" in e.get_codes().get("non_field_errors", []):
                return Response(
                    {**serializer.errors, "code": "inactive"}, status=status.HTTP_400_BAD_REQUEST
                )
            raise
        user = serializer.validated_data["user"]
        login(request, user)
        # Sin "Recordarme" la sesión caduca al cerrar el navegador.
        request.session.set_expiry(None if serializer.validated_data["remember"] else 0)
        return Response(UserSerializer(user).data)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


RELOAD_TARGET = Decimal("1000.00")


class ReloadView(APIView):
    """Recarga el saldo virtual hasta 1.000 fichas (sin dinero real)."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        with transaction.atomic():
            user = get_user_model().objects.select_for_update().get(pk=request.user.pk)
            if user.virtual_balance >= RELOAD_TARGET:
                return Response(
                    {"detail": "Ya tienes 1.000 fichas o más."}, status=status.HTTP_400_BAD_REQUEST
                )
            amount = RELOAD_TARGET - user.virtual_balance
            user.virtual_balance = RELOAD_TARGET
            user.save(update_fields=["virtual_balance"])
            BalanceTransaction.objects.create(
                user=user, kind=BalanceTransaction.Kind.RELOAD, amount=amount, balance_after=RELOAD_TARGET
            )
        return Response(UserSerializer(user).data)
