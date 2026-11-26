"""El motor de juego es Python puro: importarlo no carga Django."""

import subprocess
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[3]


def test_el_motor_no_depende_de_django():
    code = "import sys, apps.game.engine; print('django' in sys.modules)"
    out = subprocess.run(
        [sys.executable, "-c", code], cwd=BACKEND_DIR, capture_output=True, text=True, check=True
    )
    assert out.stdout.strip() == "False"
