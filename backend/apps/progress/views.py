from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from . import stats


@api_view(["GET"])
def status(request):
    """Punto de entrada del pilar."""
    return Response(
        {"pillar": "Progresar", "description": "Estadísticas de tus ejercicios de Entrenar.", "ready": True}
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def training_progress(request):
    """Aciertos y tiempos de los ejercicios del usuario, con sus 10 últimas tandas de cada uno."""
    return Response(stats.training_progress(request.user))
