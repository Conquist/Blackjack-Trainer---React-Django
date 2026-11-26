from rest_framework.decorators import api_view
from rest_framework.response import Response


@api_view(["GET"])
def health(request):
    """Comprobación rápida de que la API responde. La usa el frontend al arrancar."""
    return Response(
        {
            "status": "ok",
            "app": "Blackjack Trainer API",
            "pillars": ["Jugar", "Aprender", "Entrenar", "Progresar"],
        }
    )
