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
        user = User.objects.create_user(**validated_data)
        BalanceTransaction.objects.create(
            user=user,
            kind=BalanceTransaction.Kind.INITIAL,
            amount=user.virtual_balance,
            balance_after=user.virtual_balance,
        )
        return user


class LoginSerializer(serializers.Serializer):
    identifier = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False)
    remember = serializers.BooleanField(default=True)

    def validate(self, attrs):
        user = authenticate(
            self.context.get("request"), username=attrs["identifier"], password=attrs["password"]
        )
        if user is None:
            raise serializers.ValidationError("Usuario o contraseña incorrectos.")
        attrs["user"] = user
        return attrs
