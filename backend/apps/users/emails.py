"""Emails de la cuenta: activación y recuperación de contraseña (texto plano en español)."""

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .tokens import make_activation_token


def _send(user, template, link):
    context = {"user": user, "link": link}
    subject = render_to_string(f"users/emails/{template}_subject.txt", context).strip()
    body = render_to_string(f"users/emails/{template}.txt", context).strip() + "\n"
    send_mail(subject, body, None, [user.email])


def send_activation_email(user):
    _send(user, "activation", f"{settings.FRONTEND_URL}/activar/{make_activation_token(user)}")


def send_password_reset_email(user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    _send(user, "password_reset", f"{settings.FRONTEND_URL}/restablecer/{uid}/{token}")
