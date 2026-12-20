"""
Local-development middleware.

The browser-preview proxy forwards requests with an Origin like
http://127.0.0.1:<random-port> while the request Host stays 127.0.0.1:8000,
so Django's strict CSRF origin check rejects every POST in DEBUG.
This middleware trusts any loopback origin — DEBUG only.
"""

from django.middleware.csrf import CsrfViewMiddleware


class LocalPreviewCsrfMiddleware(CsrfViewMiddleware):
    def _origin_verified(self, request):
        origin = request.META.get('HTTP_ORIGIN', '')
        if origin.startswith(('http://127.0.0.1:', 'http://localhost:', 'http://[::1]:')):
            return True
        return super()._origin_verified(request)
