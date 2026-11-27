from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from . import services
from .models import GameSession
from .rules import DEFAULT_RULES
from .serializers import (
    ActionSerializer,
    TableRulesSerializer,
    bet_serializer,
    round_payload,
    session_payload,
)


@api_view(["GET"])
def default_rules(request):
    """Reglas de mesa por defecto (públicas)."""
    return Response(TableRulesSerializer(DEFAULT_RULES.to_dict()).data)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def current_session(request):
    """Partida abierta del usuario (se crea con las reglas por defecto si no hay) y su ronda en juego."""
    session = services.current_session(request.user)
    return Response(session_payload(session, request.user))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_session(request):
    """Nueva partida con las reglas indicadas (el resto, por defecto). Cierra la anterior."""
    data = {**DEFAULT_RULES.to_dict(), **{k: v for k, v in request.data.items() if k in services.RULE_FIELDS}}
    serializer = TableRulesSerializer(data=data)
    serializer.is_valid(raise_exception=True)
    session = services.new_session(request.user, serializer.validated_data)
    return Response(session_payload(session, request.user), status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def start_round(request, session_id):
    session = get_object_or_404(GameSession, pk=session_id, user=request.user)
    serializer = bet_serializer(session, request.data)
    serializer.is_valid(raise_exception=True)
    rnd, engine, user = services.start_round(request.user, session.pk, serializer.validated_data["bet"])
    return Response(round_payload(rnd, engine, user), status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def round_action(request, round_id):
    serializer = ActionSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    rnd, engine, user, decision = services.play(request.user, round_id, serializer.validated_data["action"])
    return Response(round_payload(rnd, engine, user, decision))
