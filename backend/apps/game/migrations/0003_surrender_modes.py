"""La rendición pasa de sí/no a tres modos: sin rendición, temprana y tardía.

Las partidas guardadas con rendición eran de rendición temprana (la única que había)."""

from django.db import migrations, models
from django.db.models import Q


def booleans_to_modes(apps, schema_editor):
    GameSession = apps.get_model("game", "GameSession")
    GameSession.objects.filter(surrender=True).update(surrender_mode="early")
    GameSession.objects.filter(surrender=False).update(surrender_mode="none")


def modes_to_booleans(apps, schema_editor):
    GameSession = apps.get_model("game", "GameSession")
    GameSession.objects.update(surrender=True)
    GameSession.objects.filter(surrender_mode="none").update(surrender=False)


class Migration(migrations.Migration):

    dependencies = [
        ("game", "0002_round_engine_state_and_early_surrender"),
    ]

    operations = [
        migrations.AddField(
            model_name="gamesession",
            name="surrender_mode",
            field=models.CharField(default="early", max_length=5),
        ),
        migrations.RunPython(booleans_to_modes, modes_to_booleans),
        migrations.RemoveField(model_name="gamesession", name="surrender"),
        migrations.RenameField(model_name="gamesession", old_name="surrender_mode", new_name="surrender"),
        migrations.AlterField(
            model_name="gamesession",
            name="surrender",
            field=models.CharField(
                choices=[("none", "Sin rendición"), ("early", "Temprana"), ("late", "Tardía")],
                default="early",
                max_length=5,
                verbose_name="rendición",
            ),
        ),
        migrations.AddConstraint(
            model_name="gamesession",
            constraint=models.CheckConstraint(
                condition=Q(surrender__in=("none", "early", "late")), name="game_session_surrender_valid"
            ),
        ),
    ]
