from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import F

from apps.academy.content import LEVELS
from apps.academy.models import Lesson, Level

# Desplazamiento temporal de números y órdenes: permite reordenar sin chocar con las UNIQUE.
_SHIFT = 1000


class Command(BaseCommand):
    help = (
        "Carga o actualiza el contenido de la academia (apps/academy/content.py) y retira las lecciones "
        "y niveles que ya no están en él. Es idempotente."
    )

    @transaction.atomic
    def handle(self, *args, **options):
        level_slugs = [lv["slug"] for lv in LEVELS]
        lesson_slugs = [ls["slug"] for lv in LEVELS for ls in lv["lessons"]]
        # Primero lo retirado (las lecciones antes que los niveles: Level es PROTECT).
        Lesson.objects.exclude(slug__in=lesson_slugs).delete()
        Level.objects.exclude(slug__in=level_slugs).delete()

        Level.objects.update(number=F("number") + _SHIFT)
        Lesson.objects.update(order=F("order") + _SHIFT)

        lessons = 0
        for number, level_data in enumerate(LEVELS, start=1):
            level, _ = Level.objects.update_or_create(
                slug=level_data["slug"],
                defaults={"number": number, "title": level_data["title"]},
            )
            for order, data in enumerate(level_data["lessons"], start=1):
                Lesson.objects.update_or_create(
                    slug=data["slug"],
                    defaults={
                        "level": level,
                        "order": order,
                        "title": data["title"],
                        "reading_minutes": data["reading_minutes"],
                        "body": data["body"],
                        "illustration": data["illustration"],
                        "quiz": data.get("quiz"),
                    },
                )
                lessons += 1

        self.stdout.write(self.style.SUCCESS(f"Academia cargada: {len(LEVELS)} niveles y {lessons} lecciones."))
