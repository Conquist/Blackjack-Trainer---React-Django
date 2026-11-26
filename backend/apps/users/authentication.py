from rest_framework.authentication import SessionAuthentication


class SessionAuthentication401(SessionAuthentication):
    """Autenticación por sesión de Django que responde 401 (no 403) a quien no ha iniciado sesión.

    DRF solo devuelve 401 si la autenticación declara una cabecera `WWW-Authenticate`.
    Así el frontend distingue "sin sesión" (401) de "sin permiso o sin CSRF" (403).
    """

    def authenticate_header(self, request):
        return 'Session realm="api"'
