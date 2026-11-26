from rest_framework.decorators import api_view
from rest_framework.response import Response

from .rules import DEFAULT_RULES
from .serializers import TableRulesSerializer


@api_view(["GET"])
def default_rules(request):
    """Devuelve las reglas de mesa por defecto (endpoint de ejemplo para el frontend)."""
    return Response(TableRulesSerializer(DEFAULT_RULES.to_dict()).data)
