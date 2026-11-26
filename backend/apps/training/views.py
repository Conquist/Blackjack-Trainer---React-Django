from rest_framework.decorators import api_view
from rest_framework.response import Response


@api_view(["GET"])
def status(request):
    """Punto de entrada del pilar. Se irá sustituyendo por los endpoints reales."""
    return Response({"pillar": "Entrenar", "description": "Ejercicios de Hi-Lo, Running Count, True Count y velocidad.", "ready": False})
