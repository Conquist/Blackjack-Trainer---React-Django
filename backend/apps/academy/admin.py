from django.contrib import admin

from .models import Lesson, Level


class LessonInline(admin.TabularInline):
    model = Lesson
    fields = ("order", "title", "slug", "reading_minutes")
    extra = 0


@admin.register(Level)
class LevelAdmin(admin.ModelAdmin):
    list_display = ("number", "title", "slug")
    inlines = [LessonInline]


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ("title", "level", "order", "reading_minutes")
    list_filter = ("level",)
