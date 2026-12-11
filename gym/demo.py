import logging
import threading
from io import StringIO

from django.core.management import call_command

logger = logging.getLogger(__name__)

_lock = threading.Lock()
_initialized = False


def ensure_demo_database():
    """Готовит временную SQLite-базу для демо-деплоя на Vercel.

    Вызывается из middleware только когда settings.DEMO_SQLITE = True.
    Миграции и seed_data идемпотентны, поэтому повторный запуск безопасен.
    """
    global _initialized
    if _initialized:
        return

    with _lock:
        if _initialized:
            return

        try:
            quiet = StringIO()
            call_command("migrate", interactive=False, verbosity=0, stdout=quiet)

            from django.contrib.auth import get_user_model

            from .models import Workout

            users_exist = get_user_model().objects.filter(
                username="client1"
            ).exists()
            if not Workout.objects.exists() or not users_exist:
                call_command("seed_data", verbosity=0, stdout=quiet)

            _initialized = True
        except Exception:
            # Не помечаем инициализацию успешной: следующая попытка
            # (например, /health/) повторит миграции и покажет ошибку.
            logger.exception("Не удалось подготовить демо-базу SQLite")
