from django.conf import settings

from .demo import ensure_demo_database


class DemoDatabaseMiddleware:
    """Поднимает временную SQLite-базу при первом запросе в демо-режиме."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if getattr(settings, "DEMO_SQLITE", False):
            ensure_demo_database()
        return self.get_response(request)
