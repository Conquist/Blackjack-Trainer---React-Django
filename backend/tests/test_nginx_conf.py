"""frontend/nginx.conf no pisa el X-Forwarded-Proto del proxy de fuera: lo reenvía tal cual y
solo usa $scheme si no llega ninguno. La comprobación de que funciona de verdad (nginx real
delante de Django) está en tests/docker/test_compose.py."""

import re
from pathlib import Path

import pytest

NGINX_CONF = Path(__file__).resolve().parents[2] / "frontend" / "nginx.conf"

# La imagen de tests del backend (backend-tests en docker-compose) solo copia backend/.
pytestmark = pytest.mark.skipif(not NGINX_CONF.exists(), reason="frontend/nginx.conf no está en esta imagen")


def conf():
    # Sin comentarios para no dar por buena una directiva comentada.
    return re.sub(r"#[^\n]*", "", NGINX_CONF.read_text())


def map_de_x_forwarded_proto():
    m = re.search(r"map\s+\$http_x_forwarded_proto\s+\$(\w+)\s*\{([^}]*)\}", conf())
    assert m, "falta el map de $http_x_forwarded_proto"
    entradas = dict(re.findall(r"(\S+)\s+(\S+);", m.group(2)))
    return m.group(1), entradas


def test_el_map_reenvia_el_valor_recibido_y_si_no_hay_usa_scheme():
    _, entradas = map_de_x_forwarded_proto()
    assert entradas.get("default") == "$http_x_forwarded_proto"
    assert entradas.get("''", entradas.get('""')) == "$scheme"


def test_el_proxy_de_la_api_usa_la_variable_del_map():
    variable, _ = map_de_x_forwarded_proto()
    cabeceras = re.findall(r"proxy_set_header\s+X-Forwarded-Proto\s+(\S+);", conf(), flags=re.I)
    assert cabeceras == [f"${variable}"]


def test_el_map_esta_fuera_del_bloque_server():
    # conf.d/default.conf se incluye dentro de http {}: ahí es donde puede ir un map.
    texto = conf()
    assert texto.index("map ") < texto.index("server ")
