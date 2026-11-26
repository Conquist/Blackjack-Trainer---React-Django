from rest_framework import serializers

from .models import Lesson, Level


class LessonSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = ["slug", "title", "order", "reading_minutes"]


class LevelIndexSerializer(serializers.ModelSerializer):
    lessons = LessonSummarySerializer(many=True, read_only=True)

    class Meta:
        model = Level
        fields = ["number", "title", "slug", "lessons"]


class LevelRefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Level
        fields = ["number", "title", "slug"]


class LessonLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = ["slug", "title"]


class LessonDetailSerializer(serializers.ModelSerializer):
    level = LevelRefSerializer(read_only=True)
    previous = serializers.SerializerMethodField()
    next = serializers.SerializerMethodField()

    class Meta:
        model = Lesson
        fields = [
            "slug",
            "title",
            "order",
            "reading_minutes",
            "body",
            "illustration",
            "quiz",
            "level",
            "previous",
            "next",
        ]

    def _link(self, lesson):
        return LessonLinkSerializer(lesson).data if lesson else None

    def get_previous(self, lesson):
        return self._link(lesson.previous_in_academy())

    def get_next(self, lesson):
        return self._link(lesson.next_in_academy())
