from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from .models import BalanceTransaction

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "experience_level", "virtual_balance"]
        read_only_fields = fields


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    accept_terms = serializers.BooleanField(write_only=True)

    class Meta:
        model = User
        fields = ["username", "email", "password", "experience_level", "accept_terms"]
        extra_kwargs = {"email": {"required": True, "allow_blank": False}}

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Ya existe una cuenta con este email.")
        return value

    def validate_accept_terms(self, value):
        if value is not True:
            raise serializers.ValidationError(
                "Debes tener 18 años o más y aceptar los términos de uso."
            )
        return value

    def validate(self, attrs):
        # Los validadores de Django comparan la contraseña con el usuario y el email.
        candidate = User(username=attrs.get("username"), email=attrs.get("email"))
        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as e:
            raise serializers.ValidationError({"password": list(e.messages)})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        validated_data.pop("accept_terms")
        # La cuenta queda inactiva hasta que se abra el enlace del email de activación.
        user = User.objects.create_user(**validated_data, is_active=False)
        BalanceTransaction.objects.create(
            user=user,
            kind=BalanceTransaction.Kind.INITIAL,
            amount=user.virtual_balance,
            balance_after=user.virtual_balance,
        )
        return user


INACTIVE_MESSAGE = "Tu cuenta aún no está activada. Revisa tu correo y abre el enlace de activación."


def find_by_identifier(identifier):
    """El mismo criterio que EmailOrUsernameBackend: nombre de usuario o email sin mayúsculas."""
    return (
        User.objects.filter(username=identifier).first()
        or User.objects.filter(email__iexact=identifier).exclude(email="").first()
    )


class LoginSerializer(serializers.Serializer):
    identifier = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False)
    remember = serializers.BooleanField(default=True)

    def validate(self, attrs):
        user = authenticate(
            self.context.get("request"), username=attrs["identifier"], password=attrs["password"]
        )
        if user is None:
            # Solo con la contraseña correcta se dice que falta activar la cuenta: así el
            # mensaje no revela qué usuarios existen.
            pending = find_by_identifier(attrs["identifier"])
            if pending is not None and not pending.is_active and pending.check_password(attrs["password"]):
                raise serializers.ValidationError(INACTIVE_MESSAGE, code="inactive")
            raise serializers.ValidationError("Usuario o contraseña incorrectos.")
        attrs["user"] = user
        return attrs


class ActivateSerializer(serializers.Serializer):
    token = serializers.CharField()


class EmailSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False)
