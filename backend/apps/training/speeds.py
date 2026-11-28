"""Velocidades del Running Count: milisegundos entre carta y carta, de la más lenta a la más rápida.

Son las que ofrece Entrenar en el navegador (`frontend/src/components/train/speeds.ts`); si cambian,
hay que cambiarlas en los dos sitios (los tests de ambos lados las fijan). La API acepta cualquier
`speed_ms` entre 200 y 3000, y Progresar agrupa cada tanda en la velocidad más cercana.
"""

SPEEDS_MS = {"slow": 1600, "medium": 1200, "fast": 700}
DEFAULT_SPEED_MS = SPEEDS_MS["medium"]


def nearest_speed(speed_ms: int) -> str:
    """La velocidad más cercana a `speed_ms`; justo en medio de dos, la más lenta."""
    return min(SPEEDS_MS, key=lambda speed: (abs(SPEEDS_MS[speed] - speed_ms), -SPEEDS_MS[speed]))
