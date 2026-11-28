"""Velocidades del Running Count: las mismas que ofrece Entrenar en el navegador
(`frontend/src/components/train/speeds.ts`, fijadas también en sus tests)."""

from apps.training.speeds import DEFAULT_SPEED_MS, SPEEDS_MS


def test_las_velocidades_de_entrenar_de_la_mas_lenta_a_la_mas_rapida():
    assert list(SPEEDS_MS.items()) == [("slow", 1600), ("medium", 1200), ("fast", 700)]


def test_por_defecto_la_media():
    assert DEFAULT_SPEED_MS == 1200
