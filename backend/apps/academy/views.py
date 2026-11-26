from rest_framework.decorators import api_view
from rest_framework.response import Response


@api_view(["GET"])
def status(request):
    """Punto de entrada del pilar. Se irá sustituyendo por los endpoints reales."""
    return Response({"pillar": "Aprender", "description": "Academia por niveles, de las reglas básicas al conteo de cartas.", "ready": False})
