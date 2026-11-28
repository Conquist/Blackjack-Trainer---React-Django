"""Los ajustes de las tandas de estrategia guardaban la rendición como sí/no: pasan a los modos de la
mesa (sí era la rendición temprana; no, sin rendición)."""

from django.db import migrations


def _convert(apps, mapping):
    TrainingSession = apps.get_model("training", "TrainingSession")
    for session in TrainingSession.objects.filter(mode="basic_strategy"):
        value = session.settings.get("surrender")
        if value in mapping:
            session.settings = {**session.settings, "surrender": mapping[value]}
            session.save(update_fields=["settings"])


def booleans_to_modes(apps, schema_editor):
    _convert(apps, {True: "early", False: "none"})


def modes_to_booleans(apps, schema_editor):
    _convert(apps, {"early": True, "late": True, "none": False})


class Migration(migrations.Migration):

    dependencies = [
        ("training", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(booleans_to_modes, modes_to_booleans),
    ]
