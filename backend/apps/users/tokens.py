"""Enlaces de activación de cuenta: el id del usuario firmado con marca de tiempo.

El formato es el de TimestampSigner (`<id>:<marca>:<firma>`), con una sal propia para que
ningún otro valor firmado por Django sirva como token. Caduca a las
`ACCOUNT_ACTIVATION_MAX_AGE` segundos y es de un solo uso: una cuenta ya activa lo rechaza.
"""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import signing

SALT = "apps.users.activation"


class ActivationError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def make_activation_token(user):
    return signing.TimestampSigner(salt=SALT).sign(str(user.pk))


def check_activation_token(token):
    """Devuelve el usuario del token o lanza ActivationError("invalid" | "expired" | "used")."""
    signer = signing.TimestampSigner(salt=SALT)
    try:
        pk = signer.unsign(token, max_age=settings.ACCOUNT_ACTIVATION_MAX_AGE)
    except signing.SignatureExpired:
        raise ActivationError("expired")
    except signing.BadSignature:
        raise ActivationError("invalid")
    user = get_user_model().objects.filter(pk=pk).first()
    if user is None:
        raise ActivationError("invalid")
    if user.is_active:
        raise ActivationError("used")
    return user
