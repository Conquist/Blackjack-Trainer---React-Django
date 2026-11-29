"""Healthcheck del contenedor: GET /api/health/ con el Host del primer dominio de
DJANGO_ALLOWED_HOSTS. En producción localhost no está permitido y Django respondería 400."""

import os
import sys
import urllib.request

hosts = [h.strip() for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost").split(",") if h.strip()]
host = hosts[0].lstrip(".") if hosts else "localhost"  # ".dominio.com" admite dominio.com
if host == "*":  # solo en desarrollo: settings no admite "*" con DEBUG=0
    host = "localhost"

request = urllib.request.Request("http://127.0.0.1:8000/api/health/", headers={"Host": host})
try:
    with urllib.request.urlopen(request, timeout=3) as response:
        sys.exit(0 if response.status == 200 else 1)
except Exception:
    sys.exit(1)
