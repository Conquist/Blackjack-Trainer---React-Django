from django.db.models import Prefetch
from rest_framework import generics
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from .models import Lesson, Level
from .serializers import LessonDetailSerializer, LevelIndexSerializer

# La academia es abierta: el contenido no depende del usuario, así que la API es pública (AllowAny).


@api_view(["GET"])
def status(request):
    """Punto de entrada del pilar (lo usa el smoke test de la API)."""
    return Response(
        {"pillar": "Aprender", "description": "Academia por niveles, de las reglas básicas al conteo de cartas.", "ready": True}
    )


class LevelIndexView(generics.ListAPIView):
    """Índice de la academia: niveles en orden con el resumen de sus lecciones."""

    serializer_class = LevelIndexSerializer
    queryset = Level.objects.order_by("number").prefetch_related(
        Prefetch("lessons", queryset=Lesson.objects.order_by("order"))
    )


class LessonDetailView(generics.RetrieveAPIView):
    """Lección completa con su nivel y las lecciones anterior y siguiente."""

    serializer_class = LessonDetailSerializer

    def get_object(self):
        try:
            return Lesson.objects.select_related("level").get(slug=self.kwargs["slug"])
        except Lesson.DoesNotExist:
            # NotFound de DRF lleva el mensaje traducido ("No encontrado."), el Http404 de Django no.
            raise NotFound() from None
