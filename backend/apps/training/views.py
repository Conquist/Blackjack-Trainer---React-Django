from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from . import services
from .models import TrainingSession
from .serializers import (
    AttemptSerializer,
    StartSessionSerializer,
    TrainingAttemptSerializer,
    TrainingSessionSerializer,
)


@api_view(["GET"])
def status_view(request):
    """Punto de entrada del pilar."""
    return Response(
        {"pillar": "Entrenar", "description": "Running Count, True Count y estrategia básica.", "ready": True}
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def start_session(request):
    """Nueva sesión de un ejercicio con sus ajustes (los que falten, por defecto). Cierra la anterior."""
    serializer = StartSessionSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    session = services.start_session(request.user, **serializer.validated_data)
    return Response(TrainingSessionSerializer(session).data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def add_attempt(request, session_id):
    """Corrige un intento de la sesión y lo guarda con su acierto y su tiempo."""
    session = get_object_or_404(TrainingSession, pk=session_id, user=request.user)
    if session.finished_at is not None:
        return Response({"detail": "Esta sesión ya ha terminado: empieza otra."}, status=status.HTTP_409_CONFLICT)
    serializer = AttemptSerializer(data=request.data, context={"session": session})
    serializer.is_valid(raise_exception=True)
    attempt = services.add_attempt(session, serializer.validated_data)
    return Response(TrainingAttemptSerializer(attempt).data, status=status.HTTP_201_CREATED)
