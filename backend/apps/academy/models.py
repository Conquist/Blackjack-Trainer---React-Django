from django.db import models
from django.db.models import Q


class Level(models.Model):
    """Nivel de la academia (1 a 6). Todos están abiertos: no hay bloqueos."""

    number = models.PositiveSmallIntegerField("número", unique=True)
    title = models.CharField("título", max_length=120)
    slug = models.SlugField(max_length=80, unique=True)

    class Meta:
        verbose_name = "nivel"
        verbose_name_plural = "niveles"
        ordering = ["number"]
        constraints = [
            models.CheckConstraint(condition=Q(number__gte=1), name="academy_level_number_positive"),
        ]

    def __str__(self):
        return f"{self.number}. {self.title}"


class Lesson(models.Model):
    """Lección de un nivel. El texto se guarda como lista de párrafos y la ilustración
    como una clave que el frontend traduce a un componente."""

    level = models.ForeignKey(Level, on_delete=models.PROTECT, related_name="lessons")
    order = models.PositiveSmallIntegerField("orden")
    slug = models.SlugField(max_length=80, unique=True)
    title = models.CharField("título", max_length=160)
    reading_minutes = models.PositiveSmallIntegerField("minutos de lectura")
    body = models.JSONField("párrafos", default=list, blank=True)
    illustration = models.CharField("ilustración", max_length=60, blank=True)
    quiz = models.JSONField("test opcional", null=True, blank=True)

    class Meta:
        verbose_name = "lección"
        verbose_name_plural = "lecciones"
        ordering = ["level__number", "order"]
        constraints = [
            models.UniqueConstraint(fields=["level", "order"], name="academy_lesson_level_order_unique"),
            models.CheckConstraint(condition=Q(order__gte=1), name="academy_lesson_order_positive"),
            models.CheckConstraint(
                condition=Q(reading_minutes__gte=1), name="academy_lesson_reading_minutes_positive"
            ),
        ]

    def __str__(self):
        return self.title

    # Orden global de la academia: nivel y, dentro del nivel, orden. Admite huecos en la numeración.
    def previous_in_academy(self):
        n, o = self.level.number, self.order
        return (
            Lesson.objects.filter(Q(level__number__lt=n) | Q(level__number=n, order__lt=o))
            .order_by("-level__number", "-order")
            .first()
        )

    def next_in_academy(self):
        n, o = self.level.number, self.order
        return (
            Lesson.objects.filter(Q(level__number__gt=n) | Q(level__number=n, order__gt=o))
            .order_by("level__number", "order")
            .first()
        )
