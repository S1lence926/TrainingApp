from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from gym.models import Workout


class Command(BaseCommand):
    help = "Создаёт учебных пользователей и четыре демонстрационные тренировки."

    def handle(self, *args, **options):
        User = get_user_model()
        self._ensure_user(
            User,
            username="client1",
            password="test12345",
        )
        self._ensure_user(
            User,
            username="client2",
            password="test12345",
        )
        self._ensure_user(
            User,
            username="admin",
            password="admin12345",
            is_staff=True,
            is_superuser=True,
        )

        now = timezone.now()
        workouts = [
            {
                "title": "Вечерний пилатес",
                "direction": "Пилатес",
                "trainer_name": "Анна Смирнова",
                "start_datetime": now - timedelta(days=1),
                "free_places": 0,
            },
            {
                "title": "Силовая тренировка",
                "direction": "Силовые",
                "trainer_name": "Иван Петров",
                "start_datetime": now + timedelta(days=1),
                "free_places": 1,
            },
            {
                "title": "Функциональный тренинг",
                "direction": "Функциональный тренинг",
                "trainer_name": "Мария Ким",
                "start_datetime": now + timedelta(days=2),
                "free_places": 3,
            },
            {
                "title": "Утренняя йога",
                "direction": "Йога",
                "trainer_name": "Елена Волкова",
                "start_datetime": now + timedelta(days=3),
                "free_places": 8,
            },
        ]
        for workout_data in workouts:
            Workout.objects.get_or_create(
                title=workout_data["title"],
                defaults=workout_data,
            )

        self.stdout.write(self.style.SUCCESS("Учебные данные готовы."))
        self.stdout.write("Клиенты: client1 / client2, пароль: test12345")
        self.stdout.write("Администратор: admin, пароль: admin12345")

    @staticmethod
    def _ensure_user(User, username, password, **flags):
        user, _ = User.objects.get_or_create(username=username)
        user.set_password(password)
        for flag, value in flags.items():
            setattr(user, flag, value)
        user.save()
