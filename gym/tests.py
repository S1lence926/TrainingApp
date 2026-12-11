from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Booking, Workout

User = get_user_model()


class WorkoutListTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="client1", password="test12345"
        )
        self.other = User.objects.create_user(
            username="client2", password="test12345"
        )
        now = timezone.now()
        self.yoga = Workout.objects.create(
            title="Утренняя йога",
            direction="Йога",
            trainer_name="Елена Волкова",
            start_datetime=now + timedelta(days=1),
            free_places=5,
        )
        self.pilates = Workout.objects.create(
            title="Вечерний пилатес",
            direction="Пилатес",
            trainer_name="Анна Смирнова",
            start_datetime=now + timedelta(days=2),
            free_places=3,
        )
        self.past = Workout.objects.create(
            title="Прошедшая тренировка",
            direction="Силовые",
            trainer_name="Иван Петров",
            start_datetime=now - timedelta(days=1),
            free_places=0,
        )
        Booking.objects.create(
            workout=self.yoga,
            user=self.user,
            status=Booking.Status.ACTIVE,
        )
        Booking.objects.create(
            workout=self.yoga,
            user=self.other,
            status=Booking.Status.CANCELLED,
        )

    def test_schedule_shows_only_upcoming_workouts(self):
        response = self.client.get(reverse("workout_list"))
        self.assertContains(response, "Утренняя йога")
        self.assertContains(response, "Вечерний пилатес")
        self.assertNotContains(response, "Прошедшая тренировка")

    def test_search_and_direction_filter_work_together(self):
        response = self.client.get(
            reverse("workout_list"),
            {"q": "утренняя", "direction": "Йога"},
        )
        self.assertContains(response, "Утренняя йога")
        self.assertNotContains(response, "Вечерний пилатес")

    def test_search_works_without_direction(self):
        response = self.client.get(reverse("workout_list"), {"q": "пилатес"})
        self.assertContains(response, "Вечерний пилатес")
        self.assertNotContains(response, "Утренняя йога")

    def test_direction_works_without_search(self):
        response = self.client.get(
            reverse("workout_list"), {"direction": "Йога"}
        )
        self.assertContains(response, "Утренняя йога")
        self.assertNotContains(response, "Вечерний пилатес")

    def test_summary_is_calculated_for_filtered_queryset(self):
        response = self.client.get(reverse("workout_list"))
        summary = response.context["summary"]
        self.assertEqual(summary["workout_count"], 2)
        self.assertEqual(summary["places_sum"], 8)
        self.assertEqual(summary["places_average"], 4.0)
        self.assertEqual(summary["places_min"], 3)
        self.assertEqual(summary["places_max"], 5)

    def test_active_count_excludes_cancelled_and_keeps_zero(self):
        response = self.client.get(reverse("workout_list"))
        workouts = {w.title: w for w in response.context["workouts"]}
        self.assertEqual(workouts["Утренняя йога"].active_count, 1)
        self.assertEqual(workouts["Вечерний пилатес"].active_count, 0)

    def test_empty_queryset_message(self):
        response = self.client.get(
            reverse("workout_list"), {"q": "несуществующая"}
        )
        self.assertContains(response, "Тренировки не найдены")


class BookingTests(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(
            username="client1", password="test12345"
        )
        self.user2 = User.objects.create_user(
            username="client2", password="test12345"
        )
        now = timezone.now()
        self.workout = Workout.objects.create(
            title="Силовая тренировка",
            direction="Силовые",
            trainer_name="Иван Петров",
            start_datetime=now + timedelta(days=1),
            free_places=1,
        )
        self.past_workout = Workout.objects.create(
            title="Прошлая тренировка",
            direction="Силовые",
            trainer_name="Иван Петров",
            start_datetime=now - timedelta(days=1),
            free_places=1,
        )

    def test_booking_creates_record_and_decrements_places(self):
        self.client.force_login(self.user1)
        response = self.client.post(
            reverse("book_workout", args=[self.workout.pk]),
            {"comment": "Впервые на занятии"},
            follow=True,
        )
        self.assertRedirects(response, reverse("my_bookings"))
        booking = Booking.objects.get(workout=self.workout, user=self.user1)
        self.assertEqual(booking.status, Booking.Status.ACTIVE)
        self.assertEqual(booking.comment, "Впервые на занятии")
        self.workout.refresh_from_db()
        self.assertEqual(self.workout.free_places, 0)

    def test_second_client_sees_no_places_message(self):
        self.client.force_login(self.user1)
        self.client.post(reverse("book_workout", args=[self.workout.pk]))
        self.client.force_login(self.user2)
        response = self.client.post(
            reverse("book_workout", args=[self.workout.pk]), follow=True
        )
        self.assertContains(response, "Свободных мест больше нет.")
        self.assertFalse(
            Booking.objects.filter(
                workout=self.workout, user=self.user2
            ).exists()
        )

    def test_cannot_book_past_workout(self):
        self.client.force_login(self.user1)
        response = self.client.post(
            reverse("book_workout", args=[self.past_workout.pk]), follow=True
        )
        self.assertContains(response, "Тренировка уже началась")
        self.assertFalse(
            Booking.objects.filter(workout=self.past_workout).exists()
        )

    def test_cannot_book_twice(self):
        self.client.force_login(self.user1)
        self.client.post(reverse("book_workout", args=[self.workout.pk]))
        response = self.client.post(
            reverse("book_workout", args=[self.workout.pk]), follow=True
        )
        self.assertContains(response, "Вы уже записаны на эту тренировку.")
        self.assertEqual(
            Booking.objects.filter(
                workout=self.workout,
                user=self.user1,
                status=Booking.Status.ACTIVE,
            ).count(),
            1,
        )

    def test_guest_sees_login_prompt_on_detail(self):
        response = self.client.get(
            reverse("workout_detail", args=[self.workout.pk])
        )
        self.assertContains(response, "Войдите, чтобы забронировать место")

    def test_cancel_returns_place_only_once(self):
        self.client.force_login(self.user1)
        self.client.post(reverse("book_workout", args=[self.workout.pk]))
        booking = Booking.objects.get(workout=self.workout, user=self.user1)

        self.client.post(reverse("cancel_booking", args=[booking.pk]))
        booking.refresh_from_db()
        self.workout.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.CANCELLED)
        self.assertEqual(self.workout.free_places, 1)

        self.client.post(reverse("cancel_booking", args=[booking.pk]))
        self.workout.refresh_from_db()
        self.assertEqual(self.workout.free_places, 1)

    def test_client_can_book_again_after_cancellation(self):
        self.client.force_login(self.user1)
        self.client.post(reverse("book_workout", args=[self.workout.pk]))
        booking = Booking.objects.get(workout=self.workout, user=self.user1)
        self.client.post(reverse("cancel_booking", args=[booking.pk]))

        response = self.client.post(
            reverse("book_workout", args=[self.workout.pk]), follow=True
        )
        self.assertRedirects(response, reverse("my_bookings"))
        self.assertEqual(
            Booking.objects.filter(
                workout=self.workout,
                user=self.user1,
                status=Booking.Status.ACTIVE,
            ).count(),
            1,
        )
        self.workout.refresh_from_db()
        self.assertEqual(self.workout.free_places, 0)

    def test_cannot_cancel_past_booking(self):
        booking = Booking.objects.create(
            workout=self.past_workout,
            user=self.user1,
            status=Booking.Status.ACTIVE,
        )
        self.client.force_login(self.user1)
        response = self.client.post(
            reverse("cancel_booking", args=[booking.pk]), follow=True
        )
        self.assertContains(response, "Нельзя отменить запись")
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.ACTIVE)
