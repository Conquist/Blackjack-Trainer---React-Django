from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework import status as http
from rest_framework.response import Response

from . import balance, reset, stats


@api_view(["GET"])
def status(request):
    """Punto de entrada del pilar."""
    return Response(
        {"pillar": "Progresar", "description": "Estadísticas de tus ejercicios de Entrenar y ganancias de la mesa.", "ready": True}
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def training_progress(request):
    """Aciertos y tiempos de los ejercicios del usuario, con sus 10 últimas tandas de cada uno."""
    return Response(stats.training_progress(request.user))


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def balance_series(request):
    """Ganancias y pérdidas acumuladas mano a mano desde la última recarga de saldo."""
    return Response(balance.balance_series(request.user))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def reset_stats(request):
    """Borra las tandas de Entrenar y el historial de la mesa. El saldo y las reglas se quedan."""
    reset.reset_stats(request.user)
    return Response(status=http.HTTP_204_NO_CONTENT)
