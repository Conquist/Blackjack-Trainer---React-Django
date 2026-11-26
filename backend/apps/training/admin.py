from django.contrib import admin

from .models import TrainingAttempt, TrainingSession


@admin.register(TrainingSession)
class TrainingSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "mode", "started_at", "finished_at")
    list_filter = ("mode",)


@admin.register(TrainingAttempt)
class TrainingAttemptAdmin(admin.ModelAdmin):
    list_display = ("session", "order", "expected_answer", "user_answer", "is_correct", "response_ms")
